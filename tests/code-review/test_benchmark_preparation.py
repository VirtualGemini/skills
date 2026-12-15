"""Offline preparation contracts using only small, locally authored fixtures."""

import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest import mock


HELPER = Path(__file__).parent / "benchmark" / "prepare_evaluations.py"
SPEC = importlib.util.spec_from_file_location("benchmark_preparation", HELPER)
preparation = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(preparation)


class PreparationTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.public = self.root / "public"
        self.public.mkdir()
        self.repository = self.public / "repository"
        self.repository.mkdir()
        (self.repository / "app.py").write_text("print('sample')\n")
        self.skill = self.root / "assigned-skill"
        (self.skill / "resources").mkdir(parents=True)
        (self.skill / "SKILL.md").write_text("Read resources/review.txt.\n")
        (self.skill / "resources" / "review.txt").write_text("Check the supplied request.\n")
        self.case = {"id": "sample", "round": 1, "base": "explicit-base",
                     "head": "explicit-head", "repository": "repository",
                     "prompt": "Review {REPOSITORY} using {INPUT}/request.md.",
                     "copies": [["public/repository", "repository"],
                                ["public/request.md", "request.md"]]}
        (self.public / "request.md").write_text("Public request.\n")
        self.cases = self.root / "cases.json"
        self.output = self.root / "prepared"
        self.write_cases([self.case])

    def write_cases(self, cases):
        self.cases.write_text(json.dumps(cases))

    def prepare(self, **kwargs):
        options = dict(cases_path=self.cases, arms=[("provided", self.skill)],
                       models=["model-for-test"], output=self.output)
        options.update(kwargs)
        return preparation.prepare(**options)

    def test_only_allowlisted_public_inputs_are_copied_or_opened(self):
        private = self.root / "private-sibling"
        private.mkdir()
        private_file = private / "excluded.txt"
        private_file.write_text("Excluded sibling content.\n")
        original_open = Path.open

        def public_open(path, *args, **kwargs):
            self.assertFalse(path == private or private in path.parents,
                             "Preparation must not open private siblings")
            return original_open(path, *args, **kwargs)

        with mock.patch.object(Path, "open", public_open):
            tasks = self.prepare()
        run = Path(tasks[0]["run_root"])
        self.assertEqual({p.name for p in (run / "input").iterdir()}, {"repository", "request.md"})
        self.assertFalse((run / "artifacts").exists(), "The runner creates artifacts")
        self.assertTrue(private_file.exists())

    def test_external_relative_document_symlink_preserves_target_and_text(self):
        docs = self.public / "docs"
        docs.mkdir()
        document = docs / "decision.md"
        document.write_text("Explicitly allowlisted decision.\n")
        (self.repository / "decision.md").symlink_to("../docs/decision.md")
        self.case["copies"].append(["public/docs/decision.md", "docs/decision.md"])
        self.write_cases([self.case])
        task = self.prepare()[0]
        link = Path(task["run_root"]) / "input/repository/decision.md"
        self.assertTrue(link.is_symlink())
        self.assertEqual(os.readlink(link), "../docs/decision.md")
        self.assertEqual(link.read_bytes(), document.read_bytes())
        self.assertEqual(task["input_hashes"]["docs/decision.md"]["sha256"],
                         hashlib.sha256(document.read_bytes()).hexdigest())
        self.assertEqual(task["input_hashes"]["repository/decision.md"],
                         {"symlink": "../docs/decision.md"})

    def test_unlisted_link_target_rejected_before_copying(self):
        (self.repository / "external.md").symlink_to("../unlisted.md")
        with self.assertRaisesRegex(ValueError, "allowlisted"):
            self.prepare()
        self.assertFalse(self.output.exists())
        self.assertFalse(list(self.root.glob(".prepare-evaluations-*")))

    def test_overwrite_rejected_without_mutating_existing_output(self):
        self.prepare()
        before = preparation.inventory(self.output)
        with mock.patch.object(preparation, "materialize", side_effect=AssertionError("must not copy")):
            with self.assertRaisesRegex(ValueError, "overwrite"):
                self.prepare()
        self.assertEqual(preparation.inventory(self.output), before)

    def test_later_invalid_case_leaves_no_partial_output(self):
        bad = dict(self.case, id="later", copies=[["public/repository", "../escape"]])
        self.write_cases([self.case, bad])
        with self.assertRaises(ValueError):
            self.prepare()
        self.assertFalse(self.output.exists())
        self.assertFalse(list(self.root.glob(".prepare-evaluations-*")))

    def test_overlap_including_symlinked_parent_rejected(self):
        alias = self.root / "alias"
        alias.symlink_to(self.repository, target_is_directory=True)
        for output in (self.repository / "nested-output", alias / "nested-output"):
            with self.subTest(output=output):
                with self.assertRaisesRegex(ValueError, "overlaps"):
                    self.prepare(output=output)
                self.assertFalse(output.exists())

    def test_failed_copy_removes_staging_and_preserves_inputs(self):
        before = preparation.inventory(self.public)
        with mock.patch.object(preparation.shutil, "copy2", side_effect=OSError("simulated copy failure")):
            with self.assertRaisesRegex(OSError, "copy failure"):
                self.prepare()
        self.assertFalse(self.output.exists())
        self.assertFalse(list(self.root.glob(".prepare-evaluations-*")))
        self.assertEqual(before, preparation.inventory(self.public))

    def test_output_created_during_preparation_is_not_replaced(self):
        original_materialize = preparation.materialize

        def competing_output(plan, root):
            original_materialize(plan, root)
            self.output.mkdir(exist_ok=True)

        with mock.patch.object(preparation, "materialize", competing_output):
            with self.assertRaisesRegex(ValueError, "overwrite"):
                self.prepare()
        self.assertTrue(self.output.is_dir())
        self.assertEqual(list(self.output.iterdir()), [])
        self.assertFalse(list(self.root.glob(".prepare-evaluations-*")))

    def test_unsafe_symlinks_are_rejected_without_output(self):
        link = self.repository / "link.md"
        for target in (str(self.public / "request.md"), "../../outside.md", "link.md"):
            with self.subTest(target=target):
                link.symlink_to(target)
                try:
                    with self.assertRaises(ValueError):
                        self.prepare()
                    self.assertFalse(self.output.exists())
                finally:
                    link.unlink()

    def test_prompt_hashes_models_and_runner_records_are_frozen(self):
        tasks = self.prepare(models=["z-model", "a-model"], python_bin=Path(sys.executable))
        self.assertEqual([task["model"] for task in tasks], ["a-model", "z-model"])
        self.assertEqual(json.loads((self.output / "tasks.json").read_text()), tasks)
        for index, task in enumerate(tasks, 1):
            run = Path(task["run_root"])
            self.assertEqual(run.name, f"eval-{index:03d}")
            self.assertEqual(json.loads((run / "prepared.json").read_text()), task)
            prompt = (run / "prompt.md").read_bytes()
            self.assertEqual(task["prompt_sha256"], hashlib.sha256(prompt).hexdigest())
            self.assertEqual(task["input_hashes"], preparation.inventory(run / "input"))
            self.assertEqual(task["skill_hashes"], preparation.inventory(run / "skill"))
            for tree in ("input", "skill"):
                self.assertEqual(task[tree + "_sha256"], hashlib.sha256(
                    preparation.json_bytes(task[tree + "_hashes"])).hexdigest())
            self.assertEqual(task["head"], "explicit-head")
            self.assertEqual(task["base"], "explicit-base")
            self.assertEqual(task["reasoning_effort"], "ultra")
            self.assertIn(str(run / "input/repository"), prompt.decode())
            self.assertIn(str(Path(sys.executable)), prompt.decode())
            self.assertIn("At most 2 child-agent slots", prompt.decode())
            self.assertIn("fresh-context", prompt.decode())
            self.assertIn("No network", prompt.decode())
            self.assertIn("checkpoint", prompt.decode())
            self.assertIn("Git index/refs and skill unchanged", prompt.decode())
        frozen = tasks[0]["skill_sha256"]
        (self.skill / "resources/review.txt").write_text("Changed source after preparation.\n")
        self.assertEqual(tasks[0]["skill_sha256"], frozen)
        run = Path(tasks[0]["run_root"])
        self.assertEqual((run / "skill/resources/review.txt").read_text(), "Check the supplied request.\n")

    def test_deterministic_matrix_order_and_separate_copies(self):
        other_case = dict(self.case, id="alpha")
        self.write_cases([self.case, other_case])
        other_skill = self.root / "other-skill"
        other_skill.mkdir()
        (other_skill / "SKILL.md").write_text("Other assigned skill.\n")
        tasks = self.prepare(arms=[("z-arm", self.skill), ("a-arm", other_skill)],
                             models=["z-model", "a-model"], repetitions=2)
        self.assertEqual(len(tasks), 16)
        identities = [(t["repetition"], t["case"], t["model"], t["arm"]) for t in tasks]
        self.assertEqual(identities, sorted(identities))
        first = Path(tasks[0]["run_root"]) / "input/repository/app.py"
        second = Path(tasks[1]["run_root"]) / "input/repository/app.py"
        first.write_text("isolated change\n")
        self.assertEqual(second.read_text(), "print('sample')\n")
        self.assertEqual((self.repository / "app.py").read_text(), "print('sample')\n")

    def test_skill_resources_cannot_link_outside_assigned_skill(self):
        (self.skill / "resources/external.md").symlink_to("../../public/request.md")
        with self.assertRaisesRegex(ValueError, "escapes|allowlisted"):
            self.prepare()
        self.assertFalse(self.output.exists())

    def test_cli_works_without_optional_python(self):
        result = subprocess.run([sys.executable, "-B", str(HELPER), "--cases", str(self.cases),
                                 "--arm", "provided=" + str(self.skill), "--model", "test-model",
                                 "--output", str(self.output)], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["tasks"], 1)
        task = json.loads((self.output / "tasks.json").read_text())[0]
        self.assertIsNone(task["python_interpreter"])
        self.assertNotIn("login shell", (Path(task["run_root"]) / "prompt.md").read_text())


if __name__ == "__main__":
    unittest.main()
