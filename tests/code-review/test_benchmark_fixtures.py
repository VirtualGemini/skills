"""Verify the large fixtures' semantic ground truth without model calls."""

import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


BENCHMARK = Path(__file__).resolve().parent / "benchmark"


@unittest.skipIf(sys.version_info < (3, 11), "Large fixtures require Python 3.11+")
class BenchmarkFixtureTests(unittest.TestCase):
    def command(self, *args):
        environment = os.environ.copy()
        environment["PYTHONDONTWRITEBYTECODE"] = "1"
        environment["PATH"] = str(Path(sys.executable).parent) + os.pathsep + environment.get("PATH", "")
        result = subprocess.run([sys.executable, "-B", *map(str, args)],
                                capture_output=True, text=True, env=environment,
                                timeout=180)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_runtime_defects_controls_and_isolated_repairs(self):
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / "validation"
            self.command(BENCHMARK / "runtime/validate.py", "--work-dir", output)
            result = json.loads((output / "results.json").read_text())
            self.assertEqual(result["status"], "pass")
            self.assertEqual(result["defect_roots"], 7)
            self.assertEqual(result["negative_controls"], 6)
            self.assertEqual(result["totals"]["isolated_repairs"], 7)

    def test_integration_layers_controls_and_isolated_repairs(self):
        with tempfile.TemporaryDirectory() as tmp:
            bundle = Path(tmp) / "bundle"
            output = Path(tmp) / "validation"
            self.command(BENCHMARK / "integration/build.py", "--output", bundle)
            self.command(BENCHMARK / "integration/validate.py", "--bundle", bundle,
                         "--output", output)
            result = json.loads((output / "results.json").read_text())
            self.assertTrue(result["certified"])
            self.assertTrue(result["repaired_candidate_equivalence"])
            self.assertEqual(set(result["variants"]), {"combined", "repaired"})

    def test_heldout_ground_truth_and_control_equivalence(self):
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / "validation"
            self.command(BENCHMARK / "holdout/validate.py", "--work-dir", output)
            result = json.loads((output / "summary.json").read_text())
            self.assertEqual(result["status"], "PASS")


if __name__ == "__main__":
    unittest.main()
