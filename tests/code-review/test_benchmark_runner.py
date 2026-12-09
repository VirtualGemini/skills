"""Offline checks of outcome classification and source preservation recording."""

import importlib.util
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


SPEC = importlib.util.spec_from_file_location(
    "benchmark_runner", Path(__file__).parent / "benchmark" / "run_evaluations.py"
)
RUNNER = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(RUNNER)


class RunnerTests(unittest.TestCase):
    def prepare(self, root, behavior):
        (root / "input").mkdir()
        (root / "input" / "source.txt").write_text("review input\n")
        (root / "skill").mkdir()
        (root / "skill" / "SKILL.md").write_text("review instructions\n")
        (root / "prompt.md").write_text("Review the supplied source.\n")
        cli = root / "fake-cli"
        cli.write_text("#!" + sys.executable + "\n" +
                       "from pathlib import Path\nimport sys, json\n" +
                       "root = Path(sys.argv[sys.argv.index('-C') + 1])\n" +
                       "sys.stdin.read()\n" + behavior)
        cli.chmod(0o755)
        return cli, {"id": "offline-test", "run_root": str(root), "model": "test-model"}

    def test_success_records_inputs_and_a_completed_report(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            cli, task = self.prepare(root, "(root / 'final.md').write_text('Review complete.\\n')\n")
            result = RUNNER.execute(task, str(cli), None, 10)
            self.assertEqual(result["status"], "completed")
            self.assertTrue(result["source_unchanged"])
            self.assertEqual(result["exit_code"], 0)
            self.assertTrue(json.loads((root / "state-before.json").read_text())["input"])
            with self.assertRaises(ValueError):
                RUNNER.execute(task, str(cli), None, 10)

    def test_report_does_not_hide_failed_execution(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            cli, task = self.prepare(root, "(root / 'final.md').write_text('Partial review.\\n')\nsys.exit(9)\n")
            result = RUNNER.execute(task, str(cli), None, 10)
            self.assertEqual(result["status"], "incomplete")
            self.assertEqual(result["exit_code"], 9)
            self.assertTrue(result["report_present"])

    def test_source_mutation_is_recorded_even_with_success(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            cli, task = self.prepare(root,
                "(root / 'input/source.txt').write_text('changed\\n')\n"
                "(root / 'input/unrequested.txt').write_text('new\\n')\n"
                "(root / 'final.md').write_text('Review complete.\\n')\n")
            result = RUNNER.execute(task, str(cli), None, 10)
            self.assertFalse(result["source_unchanged"])
            self.assertEqual(result["preservation"]["input"]["changed"], ["source.txt"])
            self.assertEqual(result["preservation"]["input"]["added"], ["unrequested.txt"])

    def test_total_slot_limit_rejects_work_before_any_process_starts(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            cli, task = self.prepare(root, "raise AssertionError('must not start')\n")
            tasks = root / "tasks.json"
            tasks.write_text(json.dumps([task]))
            result = subprocess.run(
                [sys.executable, str(Path(RUNNER.__file__)),
                 "--tasks", str(tasks), "--codex", str(cli),
                 "--concurrency", "2", "--max-agents", "2",
                 "--reserved-slots", "2", "--total-slots", "5"],
                capture_output=True, text=True,
            )
            self.assertEqual(result.returncode, 2)
            self.assertIn("exceed total-slots", result.stderr)
            self.assertFalse((root / "run.json").exists())
            self.assertFalse((root / "artifacts").exists())

    def test_accepted_slot_limit_reaches_the_child_configuration(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            cli, task = self.prepare(root,
                "assert 'agents.max_concurrent_threads_per_session=2' in sys.argv\n"
                "(root / 'final.md').write_text('Review complete.\\n')\n")
            tasks = root / "tasks.json"
            tasks.write_text(json.dumps([task]))
            result = subprocess.run(
                [sys.executable, str(Path(RUNNER.__file__)),
                 "--tasks", str(tasks), "--codex", str(cli),
                 "--concurrency", "1", "--max-agents", "2",
                 "--reserved-slots", "2", "--total-slots", "5"],
                capture_output=True, text=True,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            record = json.loads((root / "run.json").read_text())
            self.assertEqual(record["status"], "completed")
            self.assertEqual(record["max_concurrent_child_agents"], 2)

    def test_prepared_source_drift_is_rejected_before_launch(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            cli, task = self.prepare(root, "raise AssertionError('must not start')\n")
            task["input_hashes"] = RUNNER.inventory(root / "input")
            (root / "input/source.txt").write_text("changed since preparation\n")
            with self.assertRaisesRegex(ValueError, "changed before execution"):
                RUNNER.execute(task, str(cli), None, 10)
            self.assertFalse((root / "run.json").exists())
            self.assertFalse((root / "artifacts").exists())

    def test_prepared_prompt_and_child_limit_cannot_change_silently(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            cli, task = self.prepare(root, "raise AssertionError('must not start')\n")
            task["prompt_sha256"] = hashlib.sha256((root / "prompt.md").read_bytes()).hexdigest()
            (root / "prompt.md").write_text("Different task.\n")
            with self.assertRaisesRegex(ValueError, "prompt changed"):
                RUNNER.execute(task, str(cli), None, 10)
            del task["prompt_sha256"]
            task["max_concurrent_child_agents"] = 1
            with self.assertRaisesRegex(ValueError, "child-agent limit"):
                RUNNER.execute(task, str(cli), None, 10, max_agents=2)
            self.assertFalse((root / "artifacts").exists())

    def test_prepared_inventories_accept_both_recorded_formats(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "source.txt").write_text("content\n")
            (root / "link.txt").symlink_to("source.txt")
            current = RUNNER.inventory(root)
            legacy = {name: ("symlink:" + entry["symlink"] if "symlink" in entry
                             else entry["sha256"]) for name, entry in current.items()}
            for expected in (current, legacy, dict(current, empty={"directory": True})):
                RUNNER.verify_prepared({"input_hashes": expected},
                                       {"input": current, "skill": {}}, b"prompt", 2)
            changed = dict(current, **{"link.txt": {"symlink": "other.txt"}})
            with self.assertRaisesRegex(ValueError, "link.txt"):
                RUNNER.verify_prepared({"input_hashes": current},
                                       {"input": changed, "skill": {}}, b"prompt", 2)


if __name__ == "__main__":
    unittest.main()
