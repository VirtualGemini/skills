"""Behavioural checks for review capture, run with Python's unittest."""

import hashlib
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "skills/engineering/code-review/scripts/freeze_review.py"
SPEC = importlib.util.spec_from_file_location("freeze_review", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class SnapshotTests(unittest.TestCase):
    def setUp(self):
        self.temp = Path(tempfile.mkdtemp(prefix="review-test-"))
        self.repo = self.temp / "repo"
        self.repo.mkdir()
        self.git("init", "-q", "-b", "main")
        self.git("config", "user.name", "Fixture")
        self.git("config", "user.email", "fixture@example.invalid")
        self.git("config", "commit.gpgsign", "false")
        self.git("config", "core.hooksPath", str(self.temp / "no-hooks"))
        self.write("service.py", "VALUE = 1\n")
        self.write("remove.txt", "old\n")
        self.write(".gitignore", "ignored*\n")
        self.git("add", ".")
        self.git("commit", "-qm", "base")
        self.base = self.git("rev-parse", "HEAD").strip()
        self.git("switch", "-qc", "candidate")
        self.write("service.py", "VALUE = 2\n")
        self.git("add", "service.py")
        self.git("commit", "-qm", "candidate")

    def tearDown(self):
        for directory, _, names in os.walk(self.temp):
            Path(directory).chmod(0o755)
            for name in names:
                p = Path(directory) / name
                if not p.is_symlink():
                    p.chmod(0o644)
        shutil.rmtree(self.temp)

    def git(self, *args):
        return subprocess.check_output(
            ["git", "-C", str(self.repo), *args], text=True,
            stderr=subprocess.DEVNULL,
        )

    def write(self, name, text):
        p = self.repo / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text)

    def capture(self, mode, extra=(), ok=True):
        output = self.temp / f"snapshot-{len(list(self.temp.iterdir()))}"
        args = [sys.executable, str(SCRIPT), "--repo", str(self.repo),
                "--mode", mode, "--output", str(output)]
        if mode in ("branch", "worktree"):
            args += ["--base", self.base]
        result = subprocess.run(args + list(extra), capture_output=True, text=True)
        self.assertEqual(result.returncode == 0, ok, result.stderr)
        if not ok:
            self.assertFalse(output.exists())
            return result
        return output, json.loads((output / "manifest.json").read_text())

    def test_scopes_and_source_preservation(self):
        self.write("service.py", "VALUE = 3\n")
        self.git("add", "service.py")
        self.write("service.py", "VALUE = 4\n")
        self.write("new file.txt", "new\n")
        self.write("ignored-data.txt", "secret fixture only\n")
        before_status = self.git("status", "--porcelain=v1", "--untracked-files=all")
        before_index = (self.repo / ".git/index").read_bytes()
        before_refs = self.git("show-ref")
        before_files = {str(p.relative_to(self.repo)): p.read_bytes()
                        for p in self.repo.rglob("*")
                        if p.is_file() and ".git" not in p.parts}
        expected = {
            "branch": ("VALUE = 1\n", "VALUE = 2\n"),
            "staged": ("VALUE = 2\n", "VALUE = 3\n"),
            "unstaged": ("VALUE = 3\n", "VALUE = 4\n"),
            "worktree": ("VALUE = 1\n", "VALUE = 4\n"),
        }
        for mode, (old, new) in expected.items():
            with self.subTest(mode=mode):
                out, manifest = self.capture(mode)
                self.assertEqual((out / "base/service.py").read_text(), old)
                self.assertEqual((out / "candidate/service.py").read_text(), new)
                self.assertEqual((out / "candidate/new file.txt").exists(),
                                 mode == "worktree")
                self.assertFalse((out / "candidate/ignored-data.txt").exists())
                MODULE.verify(out)
                self.assertTrue(manifest["changed_files"])
        self.assertEqual(self.git("status", "--porcelain=v1", "--untracked-files=all"),
                         before_status)
        self.assertEqual((self.repo / ".git/index").read_bytes(), before_index)
        self.assertEqual(self.git("show-ref"), before_refs)
        self.assertEqual({str(p.relative_to(self.repo)): p.read_bytes()
                          for p in self.repo.rglob("*")
                          if p.is_file() and ".git" not in p.parts}, before_files)

    def test_new_only_is_not_empty(self):
        self.base = self.git("rev-parse", "HEAD").strip()
        self.write("new.py", "new = True\n")
        _, manifest = self.capture("worktree")
        self.assertEqual(manifest["changed_files"], [{"path": "new.py", "status": "A"}])

    def test_staged_only_uses_index_even_when_worktree_reverts(self):
        self.write("service.py", "VALUE = 3\n")
        self.git("add", "service.py")
        self.write("service.py", "VALUE = 2\n")
        out, _ = self.capture("staged")
        self.assertEqual((out / "candidate/service.py").read_text(), "VALUE = 3\n")

    def test_deletion_rename_binary_and_executable(self):
        (self.repo / "remove.txt").unlink()
        self.git("mv", "service.py", "renamed.py")
        data = b"\0\xff\nbinary"
        (self.repo / "bytes.bin").write_bytes(data)
        (self.repo / "renamed.py").chmod(0o755)
        out, manifest = self.capture("worktree")
        statuses = {p["path"]: p["status"] for p in manifest["changed_files"]}
        self.assertEqual(statuses["remove.txt"], "D")
        self.assertEqual(statuses["service.py"], "D")
        self.assertEqual(statuses["renamed.py"], "A")
        self.assertEqual((out / "candidate/bytes.bin").read_bytes(), data)
        self.assertEqual(manifest["candidate"]["renamed.py"]["mode"], "100755")
        self.assertIn(b"GIT binary patch", (out / "review.patch").read_bytes())

    def test_ignored_external_document_symlink_is_copied(self):
        doc = self.temp / "shared.md"
        doc.write_text("Shared standards\n")
        link = self.repo / "ignored-standards.md"
        link.symlink_to(doc)
        out, manifest = self.capture("branch", ("--context", str(link)))
        record = manifest["contexts"][0]
        self.assertEqual((out / record["copy"]).read_text(), doc.read_text())
        self.assertEqual(record["sha256"], hashlib.sha256(doc.read_bytes()).hexdigest())

    def test_tracked_external_context_link_fails_in_every_scope(self):
        doc = self.temp / "shared.md"
        doc.write_text("Shared standards\n")
        link = self.repo / "standards.md"
        link.symlink_to("../shared.md")
        self.git("add", "standards.md")
        self.git("commit", "-qm", "tracked standards link")
        self.base = self.git("rev-parse", "HEAD").strip()
        self.write("service.py", "VALUE = 3\n")
        self.git("add", "service.py")
        self.git("commit", "-qm", "branch change")
        self.write("service.py", "VALUE = 4\n")
        self.git("add", "service.py")
        self.write("service.py", "VALUE = 5\n")
        before_status = self.git("status", "--porcelain=v1", "--untracked-files=all")
        before_index = (self.repo / ".git/index").read_bytes()
        before_refs = self.git("show-ref")
        for mode in ("branch", "staged", "unstaged", "worktree"):
            with self.subTest(mode=mode):
                result = self.capture(mode, ("--context", str(link)), ok=False)
                self.assertIn("leaves snapshot: standards.md", result.stderr)
                self.assertIn("--context does not exempt source links", result.stderr)
                self.assertIn("preserving link targets and modes", result.stderr)
                self.assertFalse(list(self.temp.glob(".review-capture-*")))
        self.assertEqual(self.git("status", "--porcelain=v1", "--untracked-files=all"),
                         before_status)
        self.assertEqual((self.repo / ".git/index").read_bytes(), before_index)
        self.assertEqual(self.git("show-ref"), before_refs)
        self.assertEqual(os.readlink(link), "../shared.md")
        self.assertEqual(doc.read_text(), "Shared standards\n")
        self.assertEqual((self.repo / "service.py").read_text(), "VALUE = 5\n")

    def test_context_does_not_allow_candidate_only_external_link(self):
        doc = self.temp / "shared.md"
        doc.write_text("Shared standards\n")
        link = self.repo / "standards.md"
        for target in ("../shared.md", str(doc)):
            with self.subTest(target=target):
                link.symlink_to(target)
                result = self.capture("worktree", ("--context", str(link)), ok=False)
                self.assertIn("leaves snapshot: standards.md", result.stderr)
                self.assertEqual(os.readlink(link), target)
                self.assertFalse(list(self.temp.glob(".review-capture-*")))
                link.unlink()

    def test_context_does_not_allow_base_only_external_link(self):
        doc = self.temp / "shared.md"
        doc.write_text("Shared standards\n")
        link = self.repo / "standards.md"
        link.symlink_to("../shared.md")
        self.git("add", "standards.md")
        self.git("commit", "-qm", "tracked standards link")
        self.base = self.git("rev-parse", "HEAD").strip()
        self.git("rm", "-q", "standards.md")
        self.git("commit", "-qm", "remove standards link")
        result = self.capture("branch", ("--context", str(doc)), ok=False)
        self.assertIn("leaves snapshot: standards.md", result.stderr)
        self.assertFalse(link.exists())
        self.assertEqual(self.git("show", self.base + ":standards.md"), "../shared.md")
        self.assertFalse(list(self.temp.glob(".review-capture-*")))

    def test_context_link_outside_selected_scope_is_frozen_without_live_links(self):
        doc = self.temp / "shared.md"
        doc.write_text("Shared standards\n")
        link = self.repo / "standards.md"
        link.symlink_to("../shared.md")
        self.git("add", "standards.md")
        for mode in ("branch", "unstaged"):
            with self.subTest(mode=mode):
                if mode == "unstaged":
                    self.git("reset", "-q", "HEAD", "--", "standards.md")
                    self.write("service.py", "VALUE = 3\n")
                out, manifest = self.capture(mode, ("--context", str(link)))
                self.assertNotIn("standards.md", manifest["base"])
                self.assertNotIn("standards.md", manifest["candidate"])
                self.assertEqual(manifest["changed_files"],
                                 [{"path": "service.py", "status": "M"}])
                record = manifest["contexts"][0]
                frozen = out / record["copy"]
                self.assertFalse(frozen.is_symlink())
                self.assertFalse(any(p.is_symlink() for p in out.rglob("*")))
                self.assertEqual(record["source"], str(link))
                link.unlink()
                doc.write_text("Later standards\n")
                self.assertEqual(frozen.read_text(), "Shared standards\n")
                MODULE.verify(out)
                doc.write_text("Shared standards\n")
                link.symlink_to("../shared.md")

    def test_internal_symlink_keeps_link_semantics(self):
        (self.repo / "alias.py").symlink_to("service.py")
        out, manifest = self.capture("worktree")
        self.assertEqual(os.readlink(out / "candidate/alias.py"), "service.py")
        self.assertEqual(manifest["candidate"]["alias.py"]["mode"], "120000")
        MODULE.verify(out)

    def test_external_source_symlink_fails_without_partial_output(self):
        (self.repo / "outside").symlink_to("../external")
        result = self.capture("worktree", ok=False)
        self.assertIn("leaves snapshot", result.stderr)

    def test_invalid_ref_and_empty_scope_fail_before_capture(self):
        result = self.capture("branch", ("--head", "missing-ref"), ok=False)
        self.assertTrue(result.stderr)
        result = self.capture("staged", ok=False)
        self.assertIn("empty", result.stderr)

    def test_deleted_staged_file_can_reappear_as_untracked(self):
        self.git("rm", "-q", "remove.txt")
        self.write("remove.txt", "recreated\n")
        out, _ = self.capture("worktree")
        self.assertEqual((out / "candidate/remove.txt").read_text(), "recreated\n")
        out, _ = self.capture("staged")
        self.assertFalse((out / "candidate/remove.txt").exists())

    def test_frozen_candidate_survives_original_worktree_movement(self):
        out, _ = self.capture("worktree")
        self.write("service.py", "VALUE = 999\n")
        self.git("add", "service.py")
        self.git("commit", "-qm", "later change")
        self.assertEqual((out / "candidate/service.py").read_text(), "VALUE = 2\n")
        MODULE.verify(out)

    def test_integrity_detects_modified_file_patch_and_context(self):
        doc = self.temp / "spec.md"
        doc.write_text("Requirement\n")
        for relative in ("candidate/service.py", "review.patch", "context/001-spec.md"):
            with self.subTest(relative=relative):
                out, _ = self.capture("branch", ("--context", str(doc)))
                p = out / relative
                p.chmod(0o644)
                p.write_text("changed\n")
                with self.assertRaises(MODULE.SnapshotError):
                    MODULE.verify(out)

    def test_integrity_detects_added_file(self):
        out, _ = self.capture("branch")
        (out / "candidate").chmod(0o755)
        (out / "candidate/injected").write_text("extra\n")
        with self.assertRaises(MODULE.SnapshotError):
            MODULE.verify(out)

    def test_source_check_detects_index_byte_change_when_status_is_clean(self):
        before_status = self.git("status", "--porcelain=v1", "--untracked-files=all")
        out, manifest = self.capture("branch")
        self.assertTrue(manifest["source_git_state"]["index_sha256"])
        MODULE.verify_source(out)

        source_file = self.repo / "service.py"
        info = source_file.stat()
        os.utime(source_file, ns=(info.st_atime_ns, info.st_mtime_ns + 5_000_000_000))
        index_name = Path(self.git("rev-parse", "--git-path", "index").strip())
        index_path = index_name if index_name.is_absolute() else self.repo / index_name
        initial_index = index_path.read_bytes()
        self.git("update-index", "--refresh")
        self.assertNotEqual(index_path.read_bytes(), initial_index)
        self.assertEqual(
            self.git("status", "--porcelain=v1", "--untracked-files=all"),
            before_status,
        )

        MODULE.verify(out)
        with self.assertRaisesRegex(MODULE.SnapshotError, "index_sha256"):
            MODULE.verify_source(out)
        result = subprocess.run(
            [sys.executable, str(SCRIPT), "--check-source", str(out)],
            capture_output=True, text=True,
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("index_sha256", result.stderr)

    def test_source_check_detects_ref_change(self):
        out, manifest = self.capture("branch")
        self.assertTrue(manifest["source_git_state"]["refs_sha256"])
        self.git("tag", "after-capture")
        MODULE.verify(out)
        with self.assertRaisesRegex(MODULE.SnapshotError, "refs_sha256"):
            MODULE.verify_source(out)

    def test_submodule_fails_explicitly(self):
        head = self.git("rev-parse", "HEAD").strip()
        self.git("update-index", "--add", "--cacheinfo", f"160000,{head},component")
        result = self.capture("staged", ok=False)
        self.assertIn("Submodules", result.stderr)

    def test_detected_concurrent_capture_change_aborts(self):
        real = MODULE.working
        calls = 0

        def movement(*args):
            nonlocal calls
            result = real(*args)
            calls += 1
            if calls == 1:
                self.write("service.py", "VALUE = 77\n")
            return result

        args = type("Args", (), dict(
            repo=str(self.repo), mode="worktree", base=self.base,
            head="HEAD", output=str(self.temp / "concurrent"), context=[],
        ))()
        with patch.object(MODULE, "working", movement):
            with self.assertRaisesRegex(MODULE.SnapshotError, "changed during"):
                MODULE.freeze(args)
        self.assertFalse(Path(args.output).exists())

    def test_output_inside_source_is_rejected(self):
        result = self.capture("branch", ("--output", str(self.repo / "snapshot")), ok=False)
        self.assertIn("outside", result.stderr)
        self.assertFalse((self.repo / "snapshot").exists())

    def test_source_directory_symlink_is_not_followed(self):
        self.write("nested/code.py", "inside\n")
        self.git("add", "nested/code.py")
        shutil.rmtree(self.repo / "nested")
        external = self.temp / "external"
        external.mkdir()
        (external / "code.py").write_text("outside\n")
        (self.repo / "nested").symlink_to(external, target_is_directory=True)
        result = self.capture("worktree", ok=False)
        self.assertIn("directory symlink", result.stderr)

    def test_sparse_paths_are_not_misreported_as_deletions(self):
        self.git("update-index", "--skip-worktree", "remove.txt")
        (self.repo / "remove.txt").unlink()
        for mode in ("worktree", "unstaged"):
            with self.subTest(mode=mode):
                result = self.capture(mode, ok=False)
                self.assertIn("skip-worktree", result.stderr)
        out, _ = self.capture("branch")
        self.assertEqual((out / "candidate/remove.txt").read_text(), "old\n")

    def test_conflicted_index_is_not_silently_omitted(self):
        oid = self.git("rev-parse", "HEAD:service.py").strip()
        self.git("update-index", "--force-remove", "service.py")
        subprocess.run(
            ["git", "-C", str(self.repo), "update-index", "--index-info"],
            input=f"100644 {oid} 1\tservice.py\n100644 {oid} 2\tservice.py\n",
            text=True, check=True, capture_output=True,
        )
        result = self.capture("staged", ok=False)
        self.assertIn("conflicted", result.stderr)


if __name__ == "__main__":
    unittest.main()
