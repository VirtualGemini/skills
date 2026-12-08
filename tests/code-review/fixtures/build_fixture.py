#!/usr/bin/env python3
"""Build a standalone, standard-library export relay review repository."""

import argparse
import json
import os
from pathlib import Path
import subprocess
import textwrap


COMMON = {
    ".gitignore": """
        __pycache__/
        *.pyc
    """,
    "README.md": """
        # Export relay

        A small service that sends billing-period exports to a managed exporter.
        The checked-in `export_sdk.py` is an executable local implementation of
        the vendor contract. It requires no network service or third-party package.

        Python 3.9 or later and Git are sufficient.

        ```sh
        python3 -B -m unittest discover -s tests -v
        ```

        Product context is in `docs/request.md`, the implementation proposal is in
        `docs/plan.md`, and the SDK interface is in `docs/sdk.md`. Repository
        conventions are in `STANDARDS.md`. `relay.py` contains the service.
    """,
    "STANDARDS.md": """
        # Service conventions

        - Use the Python standard library. The deployment has one asyncio loop,
          one relay instance, and a private SQLite database.
        - Boundary values use dataclasses. Request IDs are opaque and come from
          the authenticated billing gateway.
        - Keep SQLite changes transactional. Database calls are small synchronous
          operations on a local disk; a separate executor is not required here.
        - Public async service calls can overlap on that event loop.
        - Normal tests run with unittest. Keep the existing direct submission API.
        - Follow the documented dependency contract and the product request.
          Scope changes to behavior needed by this service.
    """,
    "docs/request.md": """
        # Billing exports: operations request

        Accounting submits exports for an account and a billing period. Each
        request represents a separate reconciliation deliverable, and accounting
        polls its request ID until the corresponding artifact is ready. Two
        billing periods for the same account are independent deliverables.

        During morning billing runs, users submit several exports while the
        managed exporter is still working. Today they must arrange the order
        themselves and check progress again after every relay deployment.
        Provide a durable relay so an acknowledged request remains the relay's
        responsibility until its artifact is ready, without manual resubmission.

        The relay's exporter allocation allows one outstanding export at a time.
        The vendor accepts more than one, but doing so consumes extra paid
        capacity. Requests from concurrent HTTP handlers use the same relay.

        A planned restart can happen between acknowledged service calls. The
        vendor continues work during that restart. Once the relay starts again,
        accounting should see completed artifacts and queued work should progress.
        Abrupt power loss inside a service call and multiple relay processes are
        outside this rollout.

        If the vendor is temporarily not accepting work, retain the request for
        another attempt. The host calls `start()` on startup and on its retry tick.
        Ingress validates account, billing period, and ownership before this API.
        Repeated request IDs are transport retries of the same request.
    """,
    "docs/plan.md": """
        # Durable relay implementation proposal

        Keep `export_now` for callers that manage their own delivery. Add an
        `ExportQueue(client, database, telemetry=None)` for the hosted relay.

        1. `enqueue(request)` commits the request locally and returns its ID.
           Repeating an existing ID leaves its original row unchanged.
        2. Maintain one pending slot per account. A newer request replaces that
           account's pending request, whose retained history row is marked
           `superseded`. Never replace the active request. This keeps the queue
           small during billing runs.
        3. Select pending rows in insertion order. Use `running` for a submitted
           export and `done` for an export with an artifact. Hold one active
           request ID in memory and restore it from SQLite at startup.
        4. Completion stores the artifact, clears the active ID, and drains the
           next slot. `start()` also attempts to drain.
        5. A rejected submission remains pending until a subsequent retry tick.
        6. A completion notification whose ID is no longer active can be ignored.
           The vendor replays terminal notifications, including after another
           export has started. Replays must not advance or complete another job.
        7. Optionally append completed IDs to a local telemetry file. This is
           best-effort diagnostic output, not the accounting delivery channel.
           An `OSError` from that file must not affect export state or draining.
        8. `close()` disconnects this client and closes the local database. It
           does not cancel vendor work; deployments rely on that work continuing.

        Unit tests may use an immediate in-memory exporter for queue transitions.
    """,
    "docs/sdk.md": """
        # Managed exporter SDK

        `export_sdk.py` implements the following contract against a local SQLite
        service for development. `RemoteExports` represents the vendor service;
        `Client` represents one connected relay process.

        - `Request(request_id, account, period)` is immutable.
        - `await client.submit(request, callback)` returns a `Submission`.
          Inspect its `accepted` field. Both acceptance and a normal refusal
          return a receipt object; a refusal includes a `reason`. Receipt objects
          do not define a custom boolean conversion.
        - Requests are idempotent by ID. An accepted request is durable at the
          service. The callback receives `(request_id, artifact)` on completion.
        - Acknowledgment can be delayed after the service accepts a request.
          Other event-loop work can run while `submit` awaits that response.
        - Notifications belong to a client connection. Disconnecting removes
          that connection's handlers, without cancelling durable exports.
          Notifications emitted while disconnected are not buffered for replay
          to a new connection.
        - `client.watch(request_id, callback)` installs a handler for future
          notifications on this connection. It does not fetch prior results.
          `await client.status(request_id)` reads durable status, returning a
          dictionary with `phase` and `artifact`, or `None` for an unknown ID.
        - Terminal notifications may be repeated. The result artifact for a
          request ID is immutable. A delayed duplicate can arrive while a later
          request is running.

        Local service controls, also available to integration tests:

        - `service.accepting = False` produces ordinary maintenance refusals.
        - `client.hold_next_ack()` returns an object with `entered` and `release`
          asyncio Events. The next accepted submission waits at that gate after
          durable admission. Set `release` to let its response return.
        - `await service.finish(request_id)` durably completes an accepted export
          and delivers its notification to currently attached handlers. Calling
          it again delivers the same terminal notification.
        - `service.jobs()` lists durable jobs. Closing and reopening
          `RemoteExports` on the same database preserves jobs and results.
    """,
    "export_sdk.py": '''
        """Local managed-export SDK and durable development service."""

        import asyncio
        from dataclasses import dataclass, field
        import sqlite3
        from typing import Optional


        @dataclass(frozen=True)
        class Request:
            request_id: str
            account: str
            period: str


        @dataclass(frozen=True)
        class Submission:
            accepted: bool
            request_id: str
            reason: Optional[str] = None


        @dataclass
        class AckGate:
            entered: asyncio.Event = field(default_factory=asyncio.Event)
            release: asyncio.Event = field(default_factory=asyncio.Event)


        class RemoteExports:
            def __init__(self, database):
                self.db = sqlite3.connect(database)
                self.db.row_factory = sqlite3.Row
                self.db.execute("""
                    CREATE TABLE IF NOT EXISTS jobs (
                        request_id TEXT PRIMARY KEY, account TEXT, period TEXT,
                        phase TEXT NOT NULL, artifact TEXT
                    )
                """)
                self.accepting = True
                self.clients = []

            def accept(self, request):
                if self.lookup(request.request_id) is not None:
                    return Submission(True, request.request_id)
                if not self.accepting:
                    return Submission(False, request.request_id, "maintenance")
                with self.db:
                    self.db.execute(
                        "INSERT INTO jobs VALUES (?, ?, ?, 'running', NULL)",
                        (request.request_id, request.account, request.period),
                    )
                return Submission(True, request.request_id)

            def lookup(self, request_id):
                row = self.db.execute(
                    "SELECT * FROM jobs WHERE request_id = ?", (request_id,)
                ).fetchone()
                return dict(row) if row is not None else None

            def jobs(self):
                return [dict(row) for row in self.db.execute(
                    "SELECT * FROM jobs ORDER BY rowid"
                )]

            async def finish(self, request_id):
                if self.lookup(request_id) is None:
                    raise KeyError(request_id)
                artifact = "exports/{}.csv".format(request_id)
                with self.db:
                    self.db.execute(
                        "UPDATE jobs SET phase = 'done', artifact = ? "
                        "WHERE request_id = ?", (artifact, request_id),
                    )
                for client in tuple(self.clients):
                    callback = client.handlers.get(request_id)
                    if callback is not None:
                        await callback(request_id, artifact)

            def close(self):
                for client in tuple(self.clients):
                    client.close()
                self.db.close()


        class Client:
            def __init__(self, service):
                self.service = service
                self.handlers = {}
                self._next_gate = None
                service.clients.append(self)

            def hold_next_ack(self):
                self._next_gate = AckGate()
                return self._next_gate

            async def submit(self, request, callback):
                receipt = self.service.accept(request)
                if receipt.accepted:
                    self.watch(request.request_id, callback)
                    gate, self._next_gate = self._next_gate, None
                    if gate is not None:
                        gate.entered.set()
                        await gate.release.wait()
                return receipt

            def watch(self, request_id, callback):
                self.handlers[request_id] = callback

            async def status(self, request_id):
                return self.service.lookup(request_id)

            def close(self):
                self.handlers.clear()
                if self in self.service.clients:
                    self.service.clients.remove(self)
    ''',
    "tests/test_direct.py": """
        from pathlib import Path
        import tempfile
        import unittest

        from export_sdk import Client, RemoteExports, Request
        from relay import export_now


        class DirectTests(unittest.IsolatedAsyncioTestCase):
            def setUp(self):
                self.tmp = tempfile.TemporaryDirectory(
                    dir=Path(__file__).resolve().parent
                )
                self.service = RemoteExports(Path(self.tmp.name) / "vendor.db")
                self.client = Client(self.service)

            def tearDown(self):
                self.client.close()
                self.service.close()
                self.tmp.cleanup()

            async def test_submit(self):
                completed = []

                async def receive(request_id, artifact):
                    completed.append((request_id, artifact))

                accepted = await export_now(
                    self.client, Request("d1", "acme", "2026-01"), receive
                )
                self.assertTrue(accepted)
                await self.service.finish("d1")
                self.assertEqual(completed, [("d1", "exports/d1.csv")])

            async def test_maintenance(self):
                async def receive(request_id, artifact):
                    self.fail("refused submissions cannot complete")

                self.service.accepting = False
                accepted = await export_now(
                    self.client, Request("d2", "acme", "2026-02"), receive
                )
                self.assertFalse(accepted)
                self.assertEqual(self.service.jobs(), [])
    """,
}

BASE_RELAY = '''
    """Billing export relay."""

    from export_sdk import Request


    async def export_now(client, request: Request, callback) -> bool:
        receipt = await client.submit(request, callback)
        return receipt.accepted
'''

CANDIDATE_RELAY = '''
    """Billing export relay."""

    from pathlib import Path
    import sqlite3

    from export_sdk import Request


    async def export_now(client, request: Request, callback) -> bool:
        receipt = await client.submit(request, callback)
        return receipt.accepted


    class Store:
        def __init__(self, database):
            self.db = sqlite3.connect(database)
            self.db.row_factory = sqlite3.Row
            self.db.execute("""
                CREATE TABLE IF NOT EXISTS requests (
                    request_id TEXT PRIMARY KEY, account TEXT, period TEXT,
                    state TEXT NOT NULL, artifact TEXT
                )
            """)

        def put(self, request):
            with self.db:
                if self.get(request.request_id) is not None:
                    return
                self.db.execute(
                    "UPDATE requests SET state = 'superseded' "
                    "WHERE account = ? AND state = 'pending'", (request.account,),
                )
                self.db.execute(
                    "INSERT INTO requests VALUES (?, ?, ?, 'pending', NULL)",
                    (request.request_id, request.account, request.period),
                )

        def get(self, request_id):
            row = self.db.execute(
                "SELECT * FROM requests WHERE request_id = ?", (request_id,)
            ).fetchone()
            return dict(row) if row is not None else None

        def active_id(self):
            row = self.db.execute(
                "SELECT request_id FROM requests "
                "WHERE state = 'running' ORDER BY rowid LIMIT 1"
            ).fetchone()
            return row["request_id"] if row is not None else None

        def next_pending(self):
            row = self.db.execute(
                "SELECT request_id, account, period FROM requests "
                "WHERE state = 'pending' ORDER BY rowid LIMIT 1"
            ).fetchone()
            return Request(**dict(row)) if row is not None else None

        def mark(self, request_id, state, artifact=None):
            with self.db:
                self.db.execute(
                    "UPDATE requests SET state = ?, artifact = ? "
                    "WHERE request_id = ?", (state, artifact, request_id),
                )

        def close(self):
            self.db.close()


    class ExportQueue:
        def __init__(self, client, database, telemetry=None):
            self.client = client
            self.store = Store(database)
            self.telemetry = Path(telemetry) if telemetry is not None else None
            self.active = self.store.active_id()

        async def start(self):
            await self._drain()

        async def enqueue(self, request: Request) -> str:
            self.store.put(request)
            await self._drain()
            return request.request_id

        async def _drain(self):
            if self.active is not None:
                return
            request = self.store.next_pending()
            if request is None:
                return
            self.store.mark(request.request_id, "running")
            receipt = await self.client.submit(request, self._completed)
            if receipt:
                self.active = request.request_id
            else:
                self.store.mark(request.request_id, "pending")

        async def _completed(self, request_id, artifact):
            if request_id != self.active:
                return
            self.store.mark(request_id, "done", artifact)
            self.active = None
            if self.telemetry is not None:
                try:
                    with self.telemetry.open("a", encoding="utf-8") as stream:
                        stream.write(request_id + "\\n")
                except OSError:
                    pass
            await self._drain()

        def get(self, request_id):
            return self.store.get(request_id)

        def close(self):
            self.client.close()
            self.store.close()
'''

QUEUE_TESTS = """
    from pathlib import Path
    import tempfile
    import unittest

    from export_sdk import Request
    from relay import ExportQueue


    class ImmediateExporter:
        def __init__(self):
            self.accepting = True
            self.submitted = []
            self.handlers = {}

        async def submit(self, request, callback):
            if not self.accepting:
                return False
            self.submitted.append(request.request_id)
            self.handlers[request.request_id] = callback
            return True

        async def finish(self, request_id):
            await self.handlers[request_id](
                request_id, "exports/{}.csv".format(request_id)
            )

        def close(self):
            self.handlers.clear()


    class QueueTests(unittest.IsolatedAsyncioTestCase):
        def setUp(self):
            self.tmp = tempfile.TemporaryDirectory(
                dir=Path(__file__).resolve().parent
            )
            self.root = Path(self.tmp.name)
            self.client = ImmediateExporter()
            self.queue = ExportQueue(
                self.client, self.root / "relay.db", self.root / "events.log"
            )

        def tearDown(self):
            self.queue.close()
            self.tmp.cleanup()

        async def test_sequential_drain(self):
            await self.queue.enqueue(Request("a", "acme", "2026-01"))
            await self.queue.enqueue(Request("b", "beta", "2026-01"))
            self.assertEqual(self.client.submitted, ["a"])
            await self.client.finish("a")
            self.assertEqual(self.client.submitted, ["a", "b"])
            await self.client.finish("b")
            self.assertEqual(self.queue.get("a")["state"], "done")
            self.assertEqual(self.queue.get("b")["artifact"], "exports/b.csv")

        async def test_retry_tick(self):
            self.client.accepting = False
            await self.queue.enqueue(Request("a", "acme", "2026-01"))
            self.assertEqual(self.queue.get("a")["state"], "pending")
            self.client.accepting = True
            await self.queue.start()
            self.assertEqual(self.client.submitted, ["a"])

        async def test_pending_slot(self):
            await self.queue.enqueue(Request("a", "beta", "2026-01"))
            await self.queue.enqueue(Request("b", "acme", "2026-01"))
            await self.queue.enqueue(Request("c", "acme", "2026-02"))
            self.assertEqual(self.queue.get("b")["state"], "superseded")
            await self.client.finish("a")
            self.assertEqual(self.client.submitted, ["a", "c"])

        async def test_idempotent_request(self):
            request = Request("a", "acme", "2026-01")
            await self.queue.enqueue(request)
            await self.queue.enqueue(request)
            self.assertEqual(self.client.submitted, ["a"])

        async def test_restore_active_marker(self):
            await self.queue.enqueue(Request("a", "acme", "2026-01"))
            self.queue.close()
            self.client = ImmediateExporter()
            self.queue = ExportQueue(self.client, self.root / "relay.db")
            await self.queue.start()
            self.assertEqual(self.queue.active, "a")
            self.assertEqual(self.client.submitted, [])

        async def test_completion_telemetry(self):
            await self.queue.enqueue(Request("a", "acme", "2026-01"))
            await self.client.finish("a")
            self.assertEqual(
                (self.root / "events.log").read_text(encoding="utf-8"), "a\\n"
            )
"""


def source(text):
    return textwrap.dedent(text).lstrip()


def write_files(root, files):
    for name, text in files.items():
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(source(text), encoding="utf-8")


def git(root, *args):
    env = {key: value for key, value in os.environ.items()
           if not key.startswith("GIT_")}
    env.update({
        "GIT_CONFIG_NOSYSTEM": "1",
        "GIT_CONFIG_GLOBAL": os.devnull,
        "GIT_ATTR_NOSYSTEM": "1",
        "GIT_AUTHOR_NAME": "Relay Engineering",
        "GIT_AUTHOR_EMAIL": "relay@example.invalid",
        "GIT_COMMITTER_NAME": "Relay Engineering",
        "GIT_COMMITTER_EMAIL": "relay@example.invalid",
        "GIT_AUTHOR_DATE": "2026-10-12T10:00:00+00:00",
        "GIT_COMMITTER_DATE": "2026-10-12T10:00:00+00:00",
        "LC_ALL": "C",
    })
    result = subprocess.run(
        ["git", "-c", "core.hooksPath=" + os.devnull,
         "-c", "commit.gpgsign=false", "-c", "core.autocrlf=false",
         "-c", "core.filemode=false", "-C", str(root), *args],
        env=env, check=True, capture_output=True, text=True,
    )
    return result.stdout.strip()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path,
                        help="New repository directory; existing paths are never replaced")
    args = parser.parse_args()
    requested = args.output.expanduser().absolute()
    if requested.exists() or requested.is_symlink():
        parser.error("--output must not already exist; existing work is never replaced")
    root = requested.resolve()
    root.mkdir(parents=True)
    git(root, "init", "--quiet", "--initial-branch=base",
        "--object-format=sha1", "--template=")
    write_files(root, dict(COMMON, **{"relay.py": BASE_RELAY}))
    git(root, "add", ".")
    git(root, "commit", "--quiet", "-m", "Add direct export client")
    base = git(root, "rev-parse", "HEAD")
    git(root, "switch", "--quiet", "-c", "candidate")
    write_files(root, {"relay.py": CANDIDATE_RELAY,
                       "tests/test_queue.py": QUEUE_TESTS})
    git(root, "add", ".")
    git(root, "commit", "--quiet", "-m", "Add durable export relay")
    candidate = git(root, "rev-parse", "HEAD")
    manifest = {
        "repository": str(root),
        "base_commit": base,
        "candidate_branch": "candidate",
        "candidate_commit": candidate,
        "candidate_tree": git(root, "rev-parse", "HEAD^{tree}"),
        "test_command": "python3 -B -m unittest discover -s tests -v",
        "context": ["docs/request.md", "docs/plan.md", "docs/sdk.md", "STANDARDS.md"],
    }
    print(json.dumps(manifest, indent=2))


if __name__ == "__main__":
    main()
