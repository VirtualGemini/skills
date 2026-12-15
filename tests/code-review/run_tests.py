"""Run the allowlisted deterministic checks without loading holdout tests."""

import importlib.util
from pathlib import Path
import sys
import unittest


HERE = Path(__file__).resolve().parent
MODULES = (
    "test_benchmark_fixtures",
    "test_snapshot",
    "test_benchmark_preparation",
    "test_fixture",
    "test_benchmark_runner",
)
EXCLUDED_TESTS = {
    "test_benchmark_fixtures.BenchmarkFixtureTests."
    "test_heldout_ground_truth_and_control_equivalence",
}


def flatten(suite):
    for item in suite:
        if isinstance(item, unittest.TestSuite):
            yield from flatten(item)
        else:
            yield item


def load_module(name):
    path = HERE / f"{name}.py"
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load test module: {name}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def main():
    sys.path.insert(0, str(HERE))
    loader = unittest.TestLoader()
    suite = unittest.TestSuite()
    for name in MODULES:
        module = load_module(name)
        for test in flatten(loader.loadTestsFromModule(module)):
            if test.id() not in EXCLUDED_TESTS:
                suite.addTest(test)

    result = unittest.TextTestRunner(verbosity=2).run(suite)
    return 0 if result.wasSuccessful() else 1


if __name__ == "__main__":
    raise SystemExit(main())
