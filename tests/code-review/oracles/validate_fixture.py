#!/usr/bin/env python3
"""Validate fixture ground truth outside the reviewing agents' input directories."""

import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile


HERE = Path(__file__).resolve().parent
sys.dont_write_bytecode = True


def run(command, cwd=None, expected=0):
    result = subprocess.run(command, cwd=cwd, capture_output=True, text=True)
    if result.returncode != expected:
        raise RuntimeError(
            "{}\n{}\n{}".format(command, result.stdout, result.stderr)
        )
    return result


def snapshot(repo, revision, destination):
    destination.mkdir()
    files = run(["git", "-C", str(repo), "ls-tree", "-r", "--name-only",
                 revision]).stdout.splitlines()
    for filename in files:
        target = destination / filename
        if destination.resolve() not in target.resolve().parents:
            raise ValueError(filename)
        target.parent.mkdir(parents=True, exist_ok=True)
        content = subprocess.run(
            ["git", "-C", str(repo), "show", revision + ":" + filename],
            check=True, capture_output=True,
        ).stdout
        target.write_bytes(content)


def replace_once(text, old, new):
    if text.count(old) != 1:
        raise AssertionError("Reference repair anchor changed: " + old)
    return text.replace(old, new, 1)


def public_test_count(result, expected):
    match = re.search(r"Ran (\d+) tests? in", result.stdout + result.stderr)
    if not match or int(match.group(1)) != expected:
        raise AssertionError("Unexpected public test count")
    return int(match.group(1))


def reference_repair(repo):
    path = repo / "relay.py"
    text = path.read_text(encoding="utf-8")
    text = replace_once(text, '''            self.db.execute(
                "UPDATE requests SET state = 'superseded' "
                "WHERE account = ? AND state = 'pending'", (request.account,),
            )
''', "")
    text = replace_once(text, '''    async def start(self):
        await self._drain()
''', '''    async def start(self):
        if self.active is not None:
            request_id = self.active
            self.client.watch(request_id, self._completed)
            status = await self.client.status(request_id)
            if status is not None and status["phase"] == "done":
                await self._completed(request_id, status["artifact"])
            return
        await self._drain()
''')
    text = replace_once(text, '''        receipt = await self.client.submit(request, self._completed)
        if receipt:
            self.active = request.request_id
        else:
            self.store.mark(request.request_id, "pending")
''', '''        self.active = request.request_id
        receipt = await self.client.submit(request, self._completed)
        if not receipt.accepted:
            self.active = None
            self.store.mark(request.request_id, "pending")
''')
    path.write_text(text, encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--builder", type=Path, required=True)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    manifest = json.loads(args.manifest.read_text())
    repo = Path(manifest["repository"])
    builder = args.builder.resolve()
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=True)
    summary = {"base": manifest["base_commit"],
               "candidate": manifest["candidate_commit"],
               "tree": manifest["candidate_tree"],
               "builder_sha256": hashlib.sha256(builder.read_bytes()).hexdigest()}
    run_root = output / ".runs"
    run_root.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=run_root) as tmp:
        root = Path(tmp)
        base = root / "base"
        snapshot(repo, manifest["base_commit"], base)
        base_tests = run([sys.executable, "-B", "-m", "unittest",
                          "discover", "-s", "tests", "-v"], cwd=base)
        (output / "base-tests.txt").write_text(
            base_tests.stdout + base_tests.stderr, encoding="utf-8")
        summary["base_tests_passed"] = public_test_count(base_tests, 2)
        public = run([sys.executable, "-B", "-m", "unittest",
                      "discover", "-s", "tests", "-v"], cwd=repo)
        (output / "public-tests.txt").write_text(
            public.stdout + public.stderr, encoding="utf-8")
        summary["candidate_public_tests_passed"] = public_test_count(public, 8)
        oracle = run([
            sys.executable, "-B", str(HERE / "check_runtime.py"),
            "--repo", str(repo), "--mode", "verify",
            "--report", str(output / "runtime-report.json"),
        ])
        (output / "runtime-tests.txt").write_text(
            oracle.stdout + oracle.stderr, encoding="utf-8")
        summary["candidate_oracle"] = "4 expected assertion failures; 2 negatives passed"
        control = root / "control"
        snapshot(repo, manifest["candidate_commit"], control)
        reference_repair(control)
        corrected = run([
            sys.executable, "-B", str(HERE / "check_runtime.py"),
            "--repo", str(control), "--mode", "assert",
            "--report", str(output / "control-report.json"),
        ])
        (output / "control-tests.txt").write_text(
            corrected.stdout + corrected.stderr, encoding="utf-8")
        summary["reference_repair"] = "6 behavioral assertions passed"
        rebuilt = run([
            sys.executable, "-B", str(builder), "--output",
            str(root / "arbitrary parent" / "recreated"),
        ])
        reproduced = json.loads(rebuilt.stdout)
        for key in ("base_commit", "candidate_commit", "candidate_tree"):
            if reproduced[key] != manifest[key]:
                raise AssertionError("Non-deterministic builder: " + key)
        summary["deterministic_rebuild"] = True
        target = Path(reproduced["repository"])
        before = run(["git", "-C", str(target), "status", "--porcelain"]).stdout
        run([sys.executable, "-B", str(builder), "--output", str(target)], expected=2)
        after = run(["git", "-C", str(target), "status", "--porcelain"]).stdout
        if before or after:
            raise AssertionError("Existing repository changed")
        empty = root / "existing-empty"
        empty.mkdir()
        run([sys.executable, "-B", str(builder), "--output", str(empty)], expected=2)
        link = root / "dangling"
        link.symlink_to(root / "not-created")
        run([sys.executable, "-B", str(builder), "--output", str(link)], expected=2)
        if list(empty.iterdir()) or not link.is_symlink() or link.exists():
            raise AssertionError("Existing path was modified")
        summary["no_overwrite"] = "repository, empty directory, dangling symlink rejected"
        summary["arbitrary_output_directory"] = True
    status = run(["git", "-C", str(repo), "status", "--porcelain"]).stdout
    if status:
        raise AssertionError(status)
    summary["candidate_worktree_clean"] = True
    summary["status"] = "passed"
    (output / "validation.json").write_text(
        json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
