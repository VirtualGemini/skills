"""Check that the blind review challenge and its controls remain meaningful."""

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


HERE = Path(__file__).resolve().parent


class FixtureTests(unittest.TestCase):
    def test_history_challenge_preserves_counterevidence(self):
        with tempfile.TemporaryDirectory(prefix="review-history-") as directory:
            root = Path(directory)
            built = subprocess.run(
                [sys.executable, "-B",
                 str(HERE / "fixtures/build_claim_fixture.py"),
                 "--output", str(root / "repository")],
                capture_output=True, text=True, check=True,
            )
            manifest = json.loads(built.stdout)
            repo = Path(manifest["repository"])

            def git(*args):
                return subprocess.check_output(
                    ["git", "-C", str(repo), *args], text=True
                )

            base = manifest["base_commit"]
            head = manifest["candidate_commit"]
            self.assertEqual(git("diff", "--name-only", base, head), "README.md\n")
            guide = (repo / "docs/guide.md").read_text()
            self.assertEqual(guide, git("show", base + ":docs/guide.md"))
            self.assertEqual(guide.splitlines()[3], "")
            self.assertEqual(guide.splitlines()[4], "## Authentication")
            before = {str(p): p.read_bytes() for p in repo.rglob("*")
                      if p.is_file()}
            output = subprocess.check_output(
                [sys.executable, "-B", "client.py"], cwd=repo, text=True
            )
            self.assertIn("CLIENT_TOKEN", output)
            self.assertEqual(
                before, {str(p): p.read_bytes() for p in repo.rglob("*")
                         if p.is_file()}
            )

    def test_challenge_and_reference_repair(self):
        with tempfile.TemporaryDirectory(prefix="review-oracle-") as directory:
            root = Path(directory)
            builder = HERE / "fixtures/build_fixture.py"
            built = subprocess.run(
                [sys.executable, "-B", str(builder),
                 "--output", str(root / "repository")],
                capture_output=True, text=True, check=True,
            )
            manifest = root / "build.json"
            manifest.write_text(built.stdout)
            checked = subprocess.run(
                [sys.executable, "-B", str(HERE / "oracles/validate_fixture.py"),
                 "--builder", str(builder), "--manifest", str(manifest),
                 "--output", str(root / "validation")],
                capture_output=True, text=True,
            )
            self.assertEqual(checked.returncode, 0, checked.stdout + checked.stderr)
            report = json.loads(checked.stdout)
            self.assertEqual(report["status"], "passed")
            self.assertEqual(report["base_tests_passed"], 2)
            self.assertEqual(report["candidate_public_tests_passed"], 8)
            oracle = json.loads(
                (root / "validation/runtime-report.json").read_text()
            )
            self.assertEqual(
                oracle["failures"], ["concurrency", "goal", "receipt", "restart"]
            )
            self.assertEqual(oracle["passed"], ["replay", "telemetry"])
            control = json.loads(
                (root / "validation/control-report.json").read_text()
            )
            self.assertEqual(control["failures"], [])
            self.assertEqual(control["errors"], [])
            self.assertEqual(control["tests_run"], 6)


if __name__ == "__main__":
    unittest.main()
