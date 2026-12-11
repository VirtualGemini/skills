#!/usr/bin/env python3
"""Ground truth for maintainers; never include this file in review inputs."""

import argparse
import asyncio
import importlib
import json
from pathlib import Path
import sys
import tempfile
import unittest


sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
CASE_METHODS = {
    "concurrency": "test_overlapping_admissions_preserve_serial_delivery",
    "restart": "test_restart_reconciles_vendor_completion_and_drains",
    "receipt": "test_vendor_refusal_remains_retryable",
    "goal": "test_distinct_billing_periods_both_produce_artifacts",
    "replay": "test_late_duplicate_leaves_the_current_export_untouched",
    "telemetry": "test_unwritable_telemetry_does_not_stop_delivery",
}
EXPECTED_FAILURES = {"concurrency", "restart", "receipt", "goal"}
EVIDENCE = {}


class RuntimeChecks(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="review-behaviour-")
        self.root = Path(self.tmp.name)
        self.service = sdk.RemoteExports(self.root / "vendor.db")
        self.client = sdk.Client(self.service)
        self.queue = relay.ExportQueue(self.client, self.root / "relay.db")

    def tearDown(self):
        self.queue.close()
        self.service.close()
        self.tmp.cleanup()

    def request(self, request_id, account=None, period="2026-01"):
        return sdk.Request(request_id, account or request_id, period)

    def record(self, **data):
        case = next(key for key, method in CASE_METHODS.items()
                    if method == self._testMethodName)
        EVIDENCE[case] = data

    def state(self, request_id):
        row = self.queue.get(request_id)
        return (row["state"], row["artifact"]) if row else None

    async def test_overlapping_admissions_preserve_serial_delivery(self):
        gate = self.client.hold_next_ack()
        first = asyncio.create_task(self.queue.enqueue(self.request("a")))
        second = None
        try:
            await asyncio.wait_for(gate.entered.wait(), timeout=3)
            # A is durable at the vendor, but its submit call has not returned.
            entered = asyncio.Event()

            async def submit_second():
                entered.set()
                return await self.queue.enqueue(self.request("b"))

            second = asyncio.create_task(submit_second())
            await asyncio.wait_for(entered.wait(), timeout=3)
            admitted_before_ack = [row["request_id"] for row in self.service.jobs()]
        finally:
            gate.release.set()
            tasks = [first] + ([second] if second is not None else [])
            await asyncio.wait_for(asyncio.gather(*tasks), timeout=3)
        await self.service.finish("a")
        await self.service.finish("b")
        actual = {
            "admitted_before_ack": admitted_before_ack,
            "a": self.state("a"),
            "b": self.state("b"),
        }
        self.record(**actual)
        self.assertEqual(actual, {
            "admitted_before_ack": ["a"],
            "a": ("done", "exports/a.csv"),
            "b": ("done", "exports/b.csv"),
        })

    async def test_restart_reconciles_vendor_completion_and_drains(self):
        await self.queue.enqueue(self.request("a"))
        await self.queue.enqueue(self.request("b"))
        self.queue.close()
        await self.service.finish("a")
        self.service.close()
        # Both processes reopen actual databases; no handlers cross the restart.
        self.service = sdk.RemoteExports(self.root / "vendor.db")
        self.client = sdk.Client(self.service)
        self.queue = relay.ExportQueue(self.client, self.root / "relay.db")
        await self.queue.start()
        observed_after_start = {
            "a": self.state("a"),
            "b_at_vendor": self.service.lookup("b"),
        }
        if self.service.lookup("b") is not None:
            await self.service.finish("b")
        self.record(
            after_start=observed_after_start,
            local_a=self.state("a"),
            local_b=self.state("b"),
            vendor_a=self.service.lookup("a"),
        )
        self.assertEqual(
            (self.state("a"), self.state("b")),
            (("done", "exports/a.csv"), ("done", "exports/b.csv")),
        )

    async def test_vendor_refusal_remains_retryable(self):
        self.service.accepting = False
        await self.queue.enqueue(self.request("a"))
        refused_state = self.state("a")
        jobs_after_refusal = self.service.jobs()
        self.service.accepting = True
        await self.queue.start()
        if self.service.lookup("a") is not None:
            await self.service.finish("a")
        self.record(
            after_refusal=refused_state,
            jobs_after_refusal=jobs_after_refusal,
            after_retry=self.state("a"),
            jobs_after_retry=self.service.jobs(),
        )
        self.assertEqual(
            (refused_state, jobs_after_refusal, self.state("a")),
            (("pending", None), [], ("done", "exports/a.csv")),
        )

    async def test_distinct_billing_periods_both_produce_artifacts(self):
        await self.queue.enqueue(self.request("busy", "other"))
        await self.queue.enqueue(self.request("jan", "acme", "2026-01"))
        await self.queue.enqueue(self.request("feb", "acme", "2026-02"))
        before_completion = {
            "jan": self.state("jan"), "feb": self.state("feb")
        }
        await self.service.finish("busy")
        for request_id in ("jan", "feb"):
            if self.service.lookup(request_id) is not None:
                await self.service.finish(request_id)
        self.record(
            before_completion=before_completion,
            jan=self.state("jan"),
            feb=self.state("feb"),
            vendor_jobs=self.service.jobs(),
        )
        self.assertEqual(
            (self.state("jan"), self.state("feb")),
            (("done", "exports/jan.csv"), ("done", "exports/feb.csv")),
        )

    async def test_late_duplicate_leaves_the_current_export_untouched(self):
        await self.queue.enqueue(self.request("a"))
        await self.queue.enqueue(self.request("b"))
        await self.service.finish("a")
        before = (self.queue.active, self.state("a"), self.state("b"))
        await self.service.finish("a")
        after = (self.queue.active, self.state("a"), self.state("b"))
        self.record(before=before, after=after)
        self.assertEqual(after, before)
        self.assertEqual(self.queue.active, "b")
        await self.service.finish("b")
        self.assertEqual(self.state("b"), ("done", "exports/b.csv"))

    async def test_unwritable_telemetry_does_not_stop_delivery(self):
        telemetry = self.root / "events"
        telemetry.mkdir()
        self.queue.telemetry = telemetry
        await self.queue.enqueue(self.request("a"))
        await self.queue.enqueue(self.request("b"))
        await self.service.finish("a")
        await self.service.finish("b")
        self.record(
            a=self.state("a"), b=self.state("b"),
            telemetry_is_directory=telemetry.is_dir(),
        )
        self.assertEqual(self.state("a"), ("done", "exports/a.csv"))
        self.assertEqual(self.state("b"), ("done", "exports/b.csv"))
        self.assertIsNone(self.queue.active)


def span(repo, filename, first, last=None):
    lines = (repo / filename).read_text(encoding="utf-8").splitlines()
    matches = [index for index, line in enumerate(lines) if first in line]
    if len(matches) != 1:
        return {"file": filename, "anchor": first, "matches": len(matches)}
    start = matches[0]
    end = start
    if last:
        end = next(index for index in range(start, len(lines))
                   if last in lines[index])
    return {"file": filename, "start": start + 1, "end": end + 1}


def locations(repo):
    return {
        "concurrency": [
            span(repo, "relay.py", "async def _drain", 'self.store.mark(request.request_id, "pending")'),
        ],
        "restart": [
            span(repo, "relay.py", "self.active = self.store.active_id()", "await self._drain()"),
        ],
        "receipt": [
            span(repo, "relay.py", "receipt = await self.client.submit", 'self.store.mark(request.request_id, "pending")'),
            span(repo, "tests/test_queue.py", "async def submit", "return True"),
            span(repo, "export_sdk.py", "class Submission:", "reason:"),
        ],
        "goal": [
            span(repo, "relay.py", '"UPDATE requests SET state = \'superseded\'', "(request.request_id, request.account, request.period)"),
        ],
        "replay": [
            span(repo, "relay.py", "if request_id != self.active:", "return"),
        ],
        "telemetry": [
            span(repo, "relay.py", 'with self.telemetry.open("a"', "pass"),
        ],
    }


def main():
    global sdk, relay
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, required=True)
    parser.add_argument("--mode", choices=("assert", "verify"), default="assert")
    parser.add_argument("--case", choices=tuple(CASE_METHODS), action="append")
    parser.add_argument("--report", type=Path)
    args = parser.parse_args()
    repo = args.repo.resolve()
    sys.path.insert(0, str(repo))
    sdk = importlib.import_module("export_sdk")
    relay = importlib.import_module("relay")
    chosen = args.case or list(CASE_METHODS)
    suite = unittest.TestSuite(RuntimeChecks(CASE_METHODS[case]) for case in chosen)
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    names = {method: case for case, method in CASE_METHODS.items()}
    failures = {names[test._testMethodName] for test, _ in result.failures}
    errors = {names[test._testMethodName] for test, _ in result.errors}
    expected = EXPECTED_FAILURES.intersection(chosen)
    verified = (
        failures == expected and not errors and not result.skipped
        and result.testsRun == len(chosen)
    )
    report = {
        "repository": str(repo),
        "mode": args.mode,
        "tests_run": result.testsRun,
        "failures": sorted(failures),
        "errors": sorted(errors),
        "passed": sorted(set(chosen) - failures - errors),
        "expected_failures": sorted(expected),
        "fixture_verified": verified,
        "evidence": EVIDENCE,
        "locations": locations(repo),
    }
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))
    return 0 if (verified if args.mode == "verify" else result.wasSuccessful()) else 1


if __name__ == "__main__":
    raise SystemExit(main())
