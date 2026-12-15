"""Tracked source payload for the independent DocWeave benchmark family."""

from textwrap import dedent

FILES = {}


def add(path, text):
    FILES[path] = dedent(text).lstrip("\n")


add("docweave/__init__.py", '''
"""DocWeave: a local, durable document ingestion service."""

__version__ = "0.8.0"
''')

add("docweave/errors.py", '''
"""Errors crossing adapter boundaries; retries preserve the original cause."""


class DocumentError(Exception):
    """A document cannot currently be processed."""


class ObjectConflict(DocumentError):
    """An immutable key already names different content."""


class PayloadTooLarge(DocumentError):
    """The source document exceeds the configured byte budget."""


class InvalidDocument(DocumentError):
    """The source is not valid UTF-8 text."""


class WriteNotAccepted(DocumentError):
    """The publication stage did not accept an object write."""
''')

add("docweave/models.py", '''
"""Value objects shared by adapters and scheduling code."""

from dataclasses import dataclass
from hashlib import sha256
from typing import Literal


@dataclass(frozen=True)
class Change:
    tenant: str
    document: str
    revision: int
    kind: Literal["upsert", "withdraw"]
    source_key: str = ""

    @property
    def identity(self):
        # Length-prefixed components prevent separator aliases.
        parts = (self.tenant, self.document, str(self.revision), self.kind)
        canonical = "".join(f"{len(part)}:{part}" for part in parts)
        return sha256(canonical.encode()).hexdigest()

    @property
    def archive_key(self):
        components = (self.tenant, self.document, str(self.revision))
        digest = sha256(repr(components).encode()).hexdigest()
        return f"documents/{digest[:2]}/{digest}.txt"

    def validate(self):
        if not self.tenant or not self.document:
            raise ValueError("tenant and document are required")
        if self.revision < 1 or self.kind not in ("upsert", "withdraw"):
            raise ValueError("invalid revision or change kind")
        if self.kind == "upsert" and not self.source_key:
            raise ValueError("upserts require a source key")


@dataclass(frozen=True)
class Page:
    changes: tuple[Change, ...]
    next_cursor: int


@dataclass(frozen=True)
class Lease:
    change: Change
    token: str
    attempt: int
    expires_at: float


@dataclass(frozen=True)
class WriteReceipt:
    """Both creation and an identical existing object are successful writes."""

    key: str
    digest: str
    created: bool
    size: int


@dataclass(frozen=True)
class Published:
    tenant: str
    document: str
    revision: int
    archive_key: str
    digest: str
    withdrawn: bool = False
''')

add("docweave/clock.py", '''
"""Injectable time source. Persisted deadlines use seconds since the epoch."""

import threading
import time


class SystemClock:
    def now(self):
        return time.time()


class ManualClock:
    """Thread-safe clock for local replay and deterministic integration tests."""

    def __init__(self, value=1_700_000_000.0):
        self._value = float(value)
        self._lock = threading.Lock()

    def now(self):
        with self._lock:
            return self._value

    def advance(self, seconds):
        if seconds < 0:
            raise ValueError("clock cannot move backwards")
        with self._lock:
            self._value += seconds
            return self._value
''')

add("docweave/config.py", '''
"""Load the service's small, explicitly validated TOML configuration."""

from dataclasses import dataclass, fields
from pathlib import Path
import tomllib


@dataclass(frozen=True)
class Settings:
    poll_page_size: int = 100
    workers: int = 2
    lease_seconds: float = 30.0
    retry_seconds: float = 5.0
    max_attempts: int = 4
    max_payload_bytes: int = 1_048_576

    def __post_init__(self):
        integers = ("poll_page_size", "workers", "max_attempts", "max_payload_bytes")
        for name in integers:
            value = getattr(self, name)
            if type(value) is not int or value < 1:
                raise ValueError(f"{name} must be a positive integer")
        for name in ("lease_seconds", "retry_seconds"):
            value = getattr(self, name)
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                raise ValueError(f"{name} must be numeric")
            if not 0 < value < float("inf"):
                raise ValueError(f"{name} must be positive and finite")

    @classmethod
    def load(cls, path):
        with Path(path).open("rb") as stream:
            values = tomllib.load(stream)
        if set(values) - {"service"}:
            raise ValueError("only the service table is supported")
        options = values.get("service", {})
        allowed = {field.name for field in fields(cls)}
        unknown = set(options) - allowed
        if unknown:
            raise ValueError(f"unknown service options: {sorted(unknown)}")
        return cls(**options)
''')

add("docweave/paths.py", '''
"""Resolve adapter keys within their owned directory."""

from pathlib import Path


def owned_path(root, key):
    root = Path(root).resolve()
    if not key or Path(key).is_absolute():
        raise ValueError("keys must be nonempty relative paths")
    path = (root / key).resolve()
    if not path.is_relative_to(root) or path == root:
        raise ValueError("key escapes adapter root")
    return path
''')

add("docweave/source.py", '''
"""Directory-backed source with an append-only SQLite change feed."""

from pathlib import Path
import sqlite3
import threading

from .models import Change, Page
from .paths import owned_path


class DirectorySource:
    def __init__(self, root):
        self.root = Path(root)
        self.root.mkdir(parents=True, exist_ok=True)
        self._lock = threading.RLock()
        self._closed = False
        self.database = self.root / "feed.sqlite"
        with self._connect() as db:
            db.execute("""CREATE TABLE IF NOT EXISTS feed (
                position INTEGER PRIMARY KEY AUTOINCREMENT,
                tenant TEXT, document TEXT, revision INTEGER,
                kind TEXT, source_key TEXT)""")

    def _connect(self):
        return sqlite3.connect(self.database)

    def _check_open(self):
        if self._closed:
            raise RuntimeError("source is closed")

    def append(self, change, payload=None):
        change.validate()
        with self._lock:
            self._check_open()
            if change.kind == "upsert":
                if payload is None:
                    raise ValueError("upsert body is required")
                target = owned_path(self.root, change.source_key)
                target.parent.mkdir(parents=True, exist_ok=True)
                if target.exists() and target.read_bytes() != payload:
                    raise ValueError("source keys are immutable")
                target.write_bytes(payload)
            with self._connect() as db:
                cursor = db.execute(
                    "INSERT INTO feed (tenant,document,revision,kind,source_key) "
                    "VALUES (?,?,?,?,?)",
                    (change.tenant, change.document, change.revision,
                     change.kind, change.source_key),
                )
                return cursor.lastrowid

    def page(self, after, limit):
        if after < 0 or limit < 1:
            raise ValueError("invalid feed window")
        with self._lock:
            self._check_open()
            with self._connect() as db:
                rows = db.execute(
                    "SELECT * FROM feed WHERE position > ? ORDER BY position LIMIT ?",
                    (after, limit),
                ).fetchall()
            changes = tuple(Change(*row[1:]) for row in rows)
            return Page(changes, rows[-1][0] if rows else after)

    def read(self, key):
        with self._lock:
            self._check_open()
            return owned_path(self.root, key).read_bytes()

    def close(self):
        with self._lock:
            self._closed = True
''')

add("docweave/store.py", '''
"""Local immutable object adapter, used by both the CLI and integration tests."""

from hashlib import sha256
from pathlib import Path
import threading

from .errors import ObjectConflict
from .models import WriteReceipt
from .paths import owned_path


class FileObjectStore:
    def __init__(self, root):
        self.root = Path(root)
        self.root.mkdir(parents=True, exist_ok=True)
        self._lock = threading.RLock()
        self._closed = False

    def _check_open(self):
        if self._closed:
            raise RuntimeError("object store is closed")

    def put(self, key, content):
        """Return a receipt for creation or a byte-identical existing object.

        A conflicting existing object raises ObjectConflict. `created` reports
        whether this call allocated the key; it is not an acceptance flag.
        """
        digest = sha256(content).hexdigest()
        with self._lock:
            self._check_open()
            path = owned_path(self.root, key)
            path.parent.mkdir(parents=True, exist_ok=True)
            try:
                with path.open("xb") as stream:
                    stream.write(content)
                    stream.flush()
            except FileExistsError:
                if path.read_bytes() != content:
                    raise ObjectConflict(key)
                return WriteReceipt(key, digest, False, len(content))
            return WriteReceipt(key, digest, True, len(content))

    def get(self, key):
        with self._lock:
            self._check_open()
            return owned_path(self.root, key).read_bytes()

    def exists(self, key):
        with self._lock:
            self._check_open()
            return owned_path(self.root, key).is_file()

    def delete(self, key):
        """Administrative deletion; lifecycle ownership belongs to the caller."""
        with self._lock:
            self._check_open()
            owned_path(self.root, key).unlink(missing_ok=True)

    def close(self):
        with self._lock:
            self._closed = True
''')

add("docweave/queue.py", '''
"""SQLite job ledger. Every transition uses its own transaction/connection."""

from contextlib import contextmanager
from pathlib import Path
import sqlite3

from .models import Change, Lease


class Queue:
    def __init__(self, path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self._transaction() as db:
            db.executescript("""
                CREATE TABLE IF NOT EXISTS jobs (
                    id TEXT PRIMARY KEY, tenant TEXT NOT NULL,
                    document TEXT NOT NULL, revision INTEGER NOT NULL,
                    kind TEXT NOT NULL, source_key TEXT NOT NULL,
                    state TEXT NOT NULL DEFAULT 'pending',
                    generation INTEGER NOT NULL DEFAULT 0,
                    token TEXT, attempts INTEGER NOT NULL DEFAULT 0,
                    deadline REAL NOT NULL DEFAULT 0,
                    available_at REAL NOT NULL DEFAULT 0,
                    result_key TEXT, error TEXT);
                CREATE TABLE IF NOT EXISTS checkpoints (
                    name TEXT PRIMARY KEY, cursor INTEGER NOT NULL);
            """)

    @contextmanager
    def _transaction(self):
        db = sqlite3.connect(self.path, timeout=10, isolation_level=None)
        db.row_factory = sqlite3.Row
        try:
            db.execute("BEGIN IMMEDIATE")
            yield db
            db.commit()
        except BaseException:
            db.rollback()
            raise
        finally:
            db.close()

    def _insert(self, db, change):
        change.validate()
        return db.execute(
            "INSERT OR IGNORE INTO jobs "
            "(id,tenant,document,revision,kind,source_key) VALUES (?,?,?,?,?,?)",
            (change.identity, change.tenant, change.document, change.revision,
             change.kind, change.source_key),
        ).rowcount

    def enqueue(self, change):
        with self._transaction() as db:
            return bool(self._insert(db, change))

    def ingest(self, page, name="source"):
        """Persist jobs and their feed checkpoint as one durable unit."""
        with self._transaction() as db:
            inserted = sum(self._insert(db, change) for change in page.changes)
            db.execute(
                "INSERT INTO checkpoints VALUES (?,?) ON CONFLICT(name) "
                "DO UPDATE SET cursor=MAX(cursor,excluded.cursor)",
                (name, page.next_cursor),
            )
            return inserted

    def cursor(self, name="source"):
        with self._transaction() as db:
            row = db.execute("SELECT cursor FROM checkpoints WHERE name=?", (name,)).fetchone()
            return row[0] if row else 0

    def claim(self, now, lease_seconds, owner):
        with self._transaction() as db:
            row = db.execute(
                "SELECT * FROM jobs WHERE "
                "(state='pending' AND available_at <= ?) OR "
                "(state='leased' AND deadline < ?) "
                "ORDER BY revision,id LIMIT 1", (now, now),
            ).fetchone()
            if row is None:
                return None
            generation = row["generation"] + 1
            token = f"{owner}:{generation}:{row['id']}"
            deadline = now + lease_seconds
            db.execute(
                "UPDATE jobs SET state='leased',generation=?,token=?,attempts=attempts+1,"
                "deadline=?,error=NULL WHERE id=?",
                (generation, token, deadline, row["id"]),
            )
            change = Change(*(row[key] for key in
                              ("tenant", "document", "revision", "kind", "source_key")))
            return Lease(change, token, row["attempts"] + 1, deadline)

    def renew(self, lease, now, lease_seconds):
        with self._transaction() as db:
            return bool(db.execute(
                "UPDATE jobs SET deadline=? WHERE id=? AND token=? "
                "AND state='leased' AND deadline > ?",
                (now + lease_seconds, lease.change.identity, lease.token, now),
            ).rowcount)

    def complete(self, lease, result_key):
        with self._transaction() as db:
            return bool(db.execute(
                "UPDATE jobs SET state='done',result_key=?,token=NULL "
                "WHERE id=? AND state='leased'",
                (result_key, lease.change.identity),
            ).rowcount)

    def release(self, lease, now, delay, error, max_attempts):
        state = "dead" if lease.attempt >= max_attempts else "pending"
        with self._transaction() as db:
            return bool(db.execute(
                "UPDATE jobs SET state=?,available_at=?,error=?,token=NULL "
                "WHERE id=? AND token=? AND state='leased'",
                (state, now + delay, str(error), lease.change.identity, lease.token),
            ).rowcount)

    def inspect(self, identity):
        with self._transaction() as db:
            row = db.execute("SELECT * FROM jobs WHERE id=?", (identity,)).fetchone()
            return dict(row) if row else None

    def counts(self):
        with self._transaction() as db:
            return dict(db.execute("SELECT state,COUNT(*) FROM jobs GROUP BY state"))

    def ready_count(self, now):
        with self._transaction() as db:
            return db.execute(
                "SELECT COUNT(*) FROM jobs WHERE state='pending' AND available_at<=?",
                (now,),
            ).fetchone()[0]
''')

add("docweave/index.py", '''
"""Search-visible revision index, separate from retained immutable archives."""

from pathlib import Path
import sqlite3

from .models import Published


class Index:
    def __init__(self, path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as db:
            db.execute("""CREATE TABLE IF NOT EXISTS documents (
                tenant TEXT, document TEXT, revision INTEGER,
                archive_key TEXT, digest TEXT, withdrawn INTEGER,
                PRIMARY KEY (tenant, document))""")

    def _connect(self):
        return sqlite3.connect(self.path, timeout=10)

    def publish(self, item):
        with self._connect() as db:
            return bool(db.execute(
                "INSERT INTO documents VALUES (?,?,?,?,?,?) "
                "ON CONFLICT(tenant,document) DO UPDATE SET "
                "revision=excluded.revision,archive_key=excluded.archive_key,"
                "digest=excluded.digest,withdrawn=excluded.withdrawn "
                "WHERE excluded.revision >= documents.revision",
                (item.tenant, item.document, item.revision, item.archive_key,
                 item.digest, int(item.withdrawn)),
            ).rowcount)

    def withdraw(self, change):
        self.publish(Published(change.tenant, change.document, change.revision, "", "", True))

    def get(self, tenant, document, include_withdrawn=False):
        with self._connect() as db:
            row = db.execute(
                "SELECT * FROM documents WHERE tenant=? AND document=?",
                (tenant, document),
            ).fetchone()
        if row is None or (row[5] and not include_withdrawn):
            return None
        return Published(*row[:5], withdrawn=bool(row[5]))
''')

add("docweave/normalize.py", '''
"""Canonical text output has LF endings and exactly one trailing newline."""

from .errors import InvalidDocument, PayloadTooLarge


def normalize(payload, max_bytes):
    if len(payload) > max_bytes:
        raise PayloadTooLarge(f"{len(payload)} bytes exceeds {max_bytes}")
    try:
        text = payload.decode("utf-8")
    except UnicodeDecodeError as error:
        raise InvalidDocument("input must be UTF-8") from error
    text = text.replace("\\r\\n", "\\n").replace("\\r", "\\n")
    return (text.rstrip("\\n") + "\\n").encode("utf-8")
''')

add("docweave/worker.py", '''
"""One lease attempt, with idempotent writes before queue acknowledgement."""

from dataclasses import dataclass

from .errors import WriteNotAccepted
from .models import Published
from .normalize import normalize


@dataclass(frozen=True)
class Attempt:
    identity: str
    state: str
    detail: str = ""


class Worker:
    def __init__(self, queue, source, store, index, settings, clock, owner="worker"):
        self.queue = queue
        self.source = source
        self.store = store
        self.index = index
        self.settings = settings
        self.clock = clock
        self.owner = owner

    def run_once(self):
        lease = self.queue.claim(self.clock.now(), self.settings.lease_seconds, self.owner)
        if lease is None:
            return None
        try:
            return self.process(lease)
        except Exception as error:
            self.queue.release(lease, self.clock.now(), self.settings.retry_seconds,
                               type(error).__name__, self.settings.max_attempts)
            return Attempt(lease.change.identity, "retry", type(error).__name__)

    def process(self, lease):
        change = lease.change
        if change.kind == "withdraw":
            return self._withdraw(lease)
        payload = normalize(self.source.read(change.source_key), self.settings.max_payload_bytes)
        receipt = self.store.put(change.archive_key, payload)
        if not receipt.created:
            raise WriteNotAccepted(receipt.key)
        self.index.publish(Published(change.tenant, change.document, change.revision,
                                     receipt.key, receipt.digest))
        completed = self.queue.complete(lease, receipt.key)
        return Attempt(change.identity, "done" if completed else "superseded")

    def _withdraw(self, lease):
        change = lease.change
        previous = self.index.get(change.tenant, change.document)
        if previous is not None:
            self.store.delete(previous.archive_key)
        self.index.withdraw(change)
        completed = self.queue.complete(lease, "")
        return Attempt(change.identity, "done" if completed else "superseded")
''')

add("docweave/scanner.py", '''
"""Poll one feed page, advancing the cursor only with durable job insertion."""


class Scanner:
    def __init__(self, source, queue, settings):
        self.source = source
        self.queue = queue
        self.settings = settings

    def poll(self):
        cursor = self.queue.cursor()
        limit = getattr(self.settings, "scan_page_size", 100)
        page = self.source.page(cursor, limit)
        return self.queue.ingest(page)
''')

add("docweave/runtime.py", '''
"""Bounded worker pool and ownership of adapter lifetimes."""

from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import threading

from .clock import SystemClock
from .index import Index
from .queue import Queue
from .scanner import Scanner
from .source import DirectorySource
from .store import FileObjectStore
from .worker import Worker


class Runtime:
    def __init__(self, root, settings, clock=None, executor_factory=ThreadPoolExecutor,
                 source=None, store=None):
        root = Path(root)
        self.settings = settings
        self.clock = clock or SystemClock()
        self.queue = Queue(root / "state" / "jobs.sqlite")
        self.index = Index(root / "state" / "index.sqlite")
        self.source = source or DirectorySource(root / "source")
        self.store = store or FileObjectStore(root / "archive")
        self.scanner = Scanner(self.source, self.queue, settings)
        self._executor = executor_factory(max_workers=settings.workers)
        self._lock = threading.Lock()
        self._futures = set()
        self._stopped = False

    def submit_one(self):
        with self._lock:
            if self._stopped:
                raise RuntimeError("runtime has stopped")
            self._futures = {future for future in self._futures if not future.done()}
            if len(self._futures) >= self.settings.workers:
                return None
            worker = Worker(self.queue, self.source, self.store, self.index,
                            self.settings, self.clock, "pool")
            future = self._executor.submit(worker.run_once)
            self._futures.add(future)
            return future

    def run_cycle(self):
        with self._lock:
            if self._stopped:
                raise RuntimeError("runtime has stopped")
            self.scanner.poll()
        futures = [self.submit_one() for _ in range(self.settings.workers)]
        return [future.result() for future in futures if future is not None]

    def stop(self):
        with self._lock:
            if self._stopped:
                return
            self._stopped = True
        self._executor.shutdown(wait=False)
        self.source.close()
        self.store.close()

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.stop()
''')

add("docweave/cli.py", '''
"""Run a finite local poll cycle suitable for cron or a supervisor."""

import argparse
import json

from .config import Settings
from .runtime import Runtime


def main(argv=None):
    parser = argparse.ArgumentParser(description="Process one page of local documents")
    parser.add_argument("--root", required=True)
    parser.add_argument("--config", required=True)
    args = parser.parse_args(argv)
    settings = Settings.load(args.config)
    with Runtime(args.root, settings) as runtime:
        results = runtime.run_cycle()
        print(json.dumps({"attempts": [result.__dict__ for result in results if result],
                          "jobs": runtime.queue.counts()}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
''')

add("tests/__init__.py", '''
"""Public tests run with the Python standard-library unittest runner."""
''')

add("tests/support.py", '''
"""Reusable local service harness; no network clients or package dependencies."""

from pathlib import Path
from tempfile import TemporaryDirectory

from docweave.clock import ManualClock
from docweave.config import Settings
from docweave.models import Change
from docweave.runtime import Runtime
from docweave.worker import Worker


class Harness:
    def __init__(self, root=None, settings=None):
        self._temporary = TemporaryDirectory() if root is None else None
        self.root = Path(self._temporary.name if self._temporary else root)
        self.settings = settings or Settings()
        self.clock = ManualClock()
        self.runtime = self._open_runtime()

    def _open_runtime(self):
        return Runtime(self.root, self.settings, self.clock)

    def seed(self, name="guide", revision=1, payload=b"Hello\\r\\n"):
        change = Change("library", name, revision, "upsert", f"incoming/{name}-{revision}.txt")
        self.runtime.source.append(change, payload)
        return change

    def worker(self):
        runtime = self.runtime
        return Worker(runtime.queue, runtime.source, runtime.store, runtime.index,
                      self.settings, self.clock)

    def restart(self):
        """Return the service attached to the harness's durable root."""
        return self.runtime

    def close(self):
        self.runtime.stop()
        if self._temporary is not None:
            self._temporary.cleanup()

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()
''')

add("tests/test_config.py", '''
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from docweave.config import Settings


class ConfigurationTests(unittest.TestCase):
    def test_defaults_are_bounded(self):
        config = Settings()
        self.assertGreater(config.workers, 0)
        self.assertGreater(config.lease_seconds, config.retry_seconds)

    def test_read_service_table(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "service.toml"
            path.write_text("[service]\\nworkers = 3\\npoll_page_size = 9\\n")
            config = Settings.load(path)
        self.assertEqual(config.workers, 3)
        self.assertEqual(config.poll_page_size, 9)

    def test_unknown_settings_are_rejected(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "service.toml"
            path.write_text("[service]\\nworker = 3\\n")
            with self.assertRaises(ValueError):
                Settings.load(path)

    def test_invalid_values(self):
        for options in ({"workers": 0}, {"workers": True},
                        {"lease_seconds": float("nan")}, {"max_attempts": -1}):
            with self.subTest(options=options), self.assertRaises(ValueError):
                Settings(**options)
''')

add("tests/test_source.py", '''
from tempfile import TemporaryDirectory
import unittest

from docweave.models import Change
from docweave.source import DirectorySource


class DirectoryFeedTests(unittest.TestCase):
    def test_append_read_and_page(self):
        with TemporaryDirectory() as directory:
            source = DirectorySource(directory)
            one = Change("t", "one", 1, "upsert", "incoming/one.txt")
            two = Change("t", "two", 1, "upsert", "incoming/two.txt")
            source.append(one, b"One")
            source.append(two, b"Two")
            first = source.page(0, 1)
            self.assertEqual(first.changes, (one,))
            second = source.page(first.next_cursor, 1)
            self.assertEqual(second.changes, (two,))
            self.assertEqual(source.read(one.source_key), b"One")
            self.assertEqual(source.page(second.next_cursor, 1).changes, ())
            source.close()

    def test_withdrawals_have_no_body(self):
        with TemporaryDirectory() as directory:
            source = DirectorySource(directory)
            change = Change("t", "one", 2, "withdraw")
            source.append(change)
            self.assertEqual(source.page(0, 10).changes, (change,))
            source.close()

    def test_source_keys_cannot_change(self):
        with TemporaryDirectory() as directory:
            source = DirectorySource(directory)
            change = Change("t", "one", 1, "upsert", "one.txt")
            source.append(change, b"original")
            with self.assertRaises(ValueError):
                source.append(change, b"replacement")
            self.assertEqual(source.read("one.txt"), b"original")
            source.close()
''')

add("tests/test_queue.py", '''
from tempfile import TemporaryDirectory
from pathlib import Path
import unittest

from docweave.models import Change, Page
from docweave.queue import Queue


class QueueTests(unittest.TestCase):
    def setUp(self):
        self.directory = TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.queue = Queue(Path(self.directory.name) / "jobs.sqlite")
        self.change = Change("t", "book", 1, "upsert", "book.txt")
        self.queue.enqueue(self.change)

    def test_claim_and_complete(self):
        lease = self.queue.claim(100, 10, "one")
        self.assertEqual(lease.attempt, 1)
        self.assertIsNone(self.queue.claim(101, 10, "two"))
        self.assertTrue(self.queue.complete(lease, self.change.archive_key))
        self.assertEqual(self.queue.counts(), {"done": 1})

    def test_retry_delay_and_dead_letter(self):
        lease = self.queue.claim(100, 10, "one")
        self.assertTrue(self.queue.release(lease, 100, 5, "read failed", 2))
        self.assertIsNone(self.queue.claim(104, 10, "one"))
        retry = self.queue.claim(105, 10, "one")
        self.assertEqual(retry.attempt, 2)
        self.queue.release(retry, 105, 5, "still unavailable", 2)
        self.assertEqual(self.queue.counts(), {"dead": 1})

    def test_reclaim_abandoned_lease(self):
        first = self.queue.claim(100, 10, "one")
        second = self.queue.claim(111, 10, "two")
        self.assertNotEqual(first.token, second.token)
        self.assertEqual(second.attempt, 2)

    def test_active_renewal(self):
        lease = self.queue.claim(100, 10, "one")
        self.assertTrue(self.queue.renew(lease, 105, 10))
        self.assertIsNone(self.queue.claim(111, 10, "two"))

    def test_idempotent_ingest_and_checkpoint(self):
        page = Page((self.change,), 4)
        self.assertEqual(self.queue.ingest(page), 0)
        self.assertEqual(self.queue.cursor(), 4)
        reopened = Queue(self.queue.path)
        self.assertEqual(reopened.cursor(), 4)
        self.assertEqual(reopened.counts(), {"pending": 1})

    def test_invalid_ingest_rolls_back(self):
        valid = Change("t", "other", 1, "upsert", "other.txt")
        invalid = Change("t", "broken", 0, "withdraw")
        with self.assertRaises(ValueError):
            self.queue.ingest(Page((valid, invalid), 2))
        self.assertIsNone(self.queue.inspect(valid.identity))
        self.assertEqual(self.queue.cursor(), 0)
''')

add("tests/test_store.py", '''
from tempfile import TemporaryDirectory
import unittest

from docweave.errors import ObjectConflict
from docweave.store import FileObjectStore


class ObjectStoreTests(unittest.TestCase):
    def test_new_and_existing_receipts(self):
        with TemporaryDirectory() as directory:
            store = FileObjectStore(directory)
            first = store.put("documents/a.txt", b"a\\n")
            second = store.put("documents/a.txt", b"a\\n")
            self.assertTrue(first.created)
            self.assertFalse(second.created)
            self.assertEqual(first.digest, second.digest)
            self.assertEqual(store.get(first.key), b"a\\n")
            store.close()

    def test_conflicting_bytes_are_not_overwritten(self):
        with TemporaryDirectory() as directory:
            store = FileObjectStore(directory)
            store.put("a", b"one")
            with self.assertRaises(ObjectConflict):
                store.put("a", b"two")
            self.assertEqual(store.get("a"), b"one")
            store.close()

    def test_administrative_delete_is_idempotent(self):
        with TemporaryDirectory() as directory:
            store = FileObjectStore(directory)
            store.delete("missing")
            store.put("a", b"one")
            store.delete("a")
            self.assertFalse(store.exists("a"))
            store.close()
''')

add("tests/test_worker.py", '''
import unittest

from docweave.models import Change
from tests.support import Harness


class WorkerTests(unittest.TestCase):
    def test_process_document(self):
        with Harness() as harness:
            change = harness.seed()
            harness.runtime.scanner.poll()
            result = harness.worker().run_once()
            self.assertEqual(result.state, "done")
            item = harness.runtime.index.get("library", "guide")
            self.assertEqual(item.archive_key, change.archive_key)
            self.assertEqual(harness.runtime.store.get(item.archive_key), b"Hello\\n")
            self.assertEqual(harness.runtime.queue.counts(), {"done": 1})

    def test_invalid_input_schedules_retry(self):
        with Harness() as harness:
            change = harness.seed(payload=b"\\xff")
            harness.runtime.scanner.poll()
            result = harness.worker().run_once()
            self.assertEqual(result.state, "retry")
            row = harness.runtime.queue.inspect(change.identity)
            self.assertEqual(row["error"], "InvalidDocument")
            self.assertIsNone(harness.worker().run_once())

    def test_withdrawal_removes_search_visibility(self):
        with Harness() as harness:
            harness.seed()
            harness.runtime.scanner.poll()
            harness.worker().run_once()
            change = Change("library", "guide", 2, "withdraw")
            harness.runtime.source.append(change)
            harness.runtime.scanner.poll()
            self.assertEqual(harness.worker().run_once().state, "done")
            self.assertIsNone(harness.runtime.index.get("library", "guide"))
            tombstone = harness.runtime.index.get("library", "guide", True)
            self.assertTrue(tombstone.withdrawn)
''')

add("tests/test_runtime.py", '''
import unittest

from tests.support import Harness


class RuntimeTests(unittest.TestCase):
    def test_one_cycle_processes_available_work(self):
        with Harness() as harness:
            harness.seed("one")
            harness.seed("two")
            attempts = harness.runtime.run_cycle()
            self.assertEqual(len(attempts), 2)
            self.assertTrue(all(attempt.state == "done" for attempt in attempts))
            self.assertEqual(harness.runtime.queue.counts(), {"done": 2})

    def test_idle_stop_is_repeatable(self):
        with Harness() as harness:
            harness.runtime.stop()
            harness.runtime.stop()
            with self.assertRaises(RuntimeError):
                harness.runtime.submit_one()
''')

add("tests/test_scanner.py", '''
import unittest

from tests.support import Harness


class ScannerTests(unittest.TestCase):
    def test_empty_feed_does_not_advance_cursor(self):
        with Harness() as harness:
            self.assertEqual(harness.runtime.scanner.poll(), 0)
            self.assertEqual(harness.runtime.queue.cursor(), 0)

    def test_repeated_poll_does_not_duplicate_jobs(self):
        with Harness() as harness:
            harness.seed("one")
            harness.seed("two")
            self.assertEqual(harness.runtime.scanner.poll(), 2)
            self.assertEqual(harness.runtime.scanner.poll(), 0)
            self.assertEqual(harness.runtime.queue.counts(), {"pending": 2})
''')

add("tests/test_recovery.py", '''
import unittest

from tests.support import Harness


class RecoveryTests(unittest.TestCase):
    def test_enqueued_work_remains_available_after_restart(self):
        with Harness() as harness:
            change = harness.seed()
            harness.runtime.scanner.poll()
            resumed = harness.restart()
            self.assertEqual(resumed.queue.cursor(), 1)
            self.assertEqual(resumed.queue.inspect(change.identity)["state"], "pending")
            self.assertEqual(harness.worker().run_once().state, "done")

    def test_completed_work_is_not_reenqueued(self):
        with Harness() as harness:
            harness.seed()
            harness.runtime.run_cycle()
            resumed = harness.restart()
            self.assertEqual(resumed.scanner.poll(), 0)
            self.assertEqual(resumed.queue.counts(), {"done": 1})
''')

add("docs/request.md", '''
# Original product request for durable document processing

Owner: Internal Knowledge Systems
Request: DW-184

The directory importer is becoming a service for a local knowledge library.
Editors deliver immutable UTF-8 document revisions and withdrawal records into
one source feed. Search should show the newest published revision. Operations
must be able to restart the service without scanning the whole feed or losing
already discovered work.

Please add bounded parallel processing and durable retry scheduling. One poll
must ingest at most the configured page size. Preserve both the feed position
and its discovered jobs before processing starts. Repeated pages, restarts, or
an interrupted attempt may encounter an archive object written earlier.

A lease protects each attempt. At its deadline another worker may claim the
job. An older attempt must not acknowledge work owned by its replacement.
Lease renewal is allowed only while the caller still holds a live lease.

Shutdown must reject additional submissions, drain accepted work, and release
the source and archive handles after those attempts settle. Cancellation of
accepted documents is outside the scope of this release.

Withdrawals remove documents from search results. Retained archive objects are
evidence of prior published revisions and must remain available to auditors.
This service does not implement the separate archive expiration policy.

Keep the deployment self-contained. Use the standard library, a local source,
SQLite metadata, and a filesystem object adapter. Do not introduce a real cloud
connection, credentials, package installation, or a background scheduler.

Acceptance should include a real restart of local components using an existing
state directory, plus routine adapter and service tests. A successful poll does
not imply that all its discovered documents have completed processing.
''')

add("docs/decisions.md", '''
# Decisions confirmed by the product owner

These decisions resolve the request's open questions before implementation.
They are part of the accepted scope for DW-184.

1. One service process owns the source and archive adapters. Multiple worker
   threads share those adapters; SQLite serializes ledger transitions. Rolling
   deployment across multiple service processes is not in scope.
2. Feed positions are monotonically increasing integers. The durable cursor and
   jobs are recorded in the same ledger transaction. A repeated change identity
   is harmless, and feed pagination has no relationship to worker concurrency.
3. A lease occupies the half-open interval `[claim_time, deadline)`. At equality
   it is expired. Generation tokens distinguish attempts, even for the same
   owner name. Completion and retry release belong to the current generation.
4. Archive keys include tenant, document, and revision identity. Normalization
   changes line endings to LF and emits exactly one final newline. The byte
   limit applies to input, and a document equal to the limit is accepted.
5. The object adapter returns a receipt on every accepted write. An existing
   byte-identical object is accepted; different bytes at the same key conflict.
   Creation is useful telemetry, not a publication success requirement.
6. A withdrawal hides the document and records the latest withdrawn revision.
   Existing archives remain intact. Administrative object deletion remains
   available to a separate retention process, but that is outside this service.
7. The service table uses `poll_page_size`, replacing the prototype setting
   `scan_page_size`. Unknown fields are rejected. `workers` bounds outstanding
   attempts. Every call to `Scanner.poll` is independently bounded by page size.
8. The stop operation is synchronous: its return means all accepted attempts
   have settled and adapters have closed. Repeated stop calls are harmless.
9. Recovery tests must reconstruct the runtime and its adapters from the same
   durable root. They may share an injected clock across incarnations.
10. A retryable handler failure consumes one attempt. The retry delay starts
    when that attempt fails. Work waiting beyond the maximum handler attempts
    enters the dead-letter state for operator inspection.
''')

add("docs/proposal.md", '''
# DW-184 implementation proposal

## Ownership and data flow

DirectorySource owns an immutable input tree and a SQLite feed. A Scanner reads
one page after the Queue's cursor. Queue.ingest inserts document identities and
updates the cursor in a single transaction. The service can now restart without
retaining a page or a cursor in process memory.

Each Runtime owns one source, archive store, index, ledger, and bounded thread
pool. It admits one attempt per free slot. Worker claims a lease, reads and
normalizes a document, writes the immutable archive object, publishes search
metadata, and acknowledges its attempt. Failed attempts record the exception
class and become eligible again after the configured retry delay.

The source and archive adapters serialize their own local operations. Worker
threads do not retain SQLite connections. The ledger opens short transactions
for claims and transitions; it never holds a write transaction while reading a
body or writing an archive object.

## Replay and publication

The ordering is archive, index, acknowledgement. An interruption between these
stages leaves replayable work. The archive adapter verifies identical bytes when
an object exists. Search publication is monotonic by revision, so completion
order need not match discovery order. A withdrawal is represented in the index
as a newer invisible revision to prevent older work from making it visible.

The current service normalizes text only. Extraction plugins and arbitrary
binary formats can be considered later. The source's per-revision object key
must not be reused for different content.

## Runtime and configuration

The CLI processes a finite cycle. A supervisor can invoke it repeatedly. The
runtime class is also usable by a longer lived local host. A cycle polls once
and attempts up to the configured worker count. It does not promise to drain
an arbitrarily large backlog in one call.

The committed TOML uses the approved names. Config validation belongs at the
CLI boundary, and tests may construct the same Settings dataclass directly.
Stop prevents admission before draining the pool and releasing adapters.

## Validation approach

Use adapter tests for immutability, pagination, and configuration rejection.
Exercise ledger transitions with explicit timestamps. Service tests should
cover normal publication, failed input, withdrawal visibility, and restart from
an existing root. Keep wall-clock timing out of integration assertions; pass a
manual clock where deadlines are involved.

Recovery helpers own temporary directories for convenience but should rebuild
components against the original directory for a restart. The same persisted
feed and ledger must provide the second incarnation's state.

## Deployment

A supervisor provisions one writable root on local storage. Run with Python
3.11 or newer. No pip invocation, external server, or credential is required.
Database format migration is deferred until a schema change is requested.
''')

add("docs/review-scope.md", '''
# DW-184 change context

The base revision contains the local importer primitives and the one-pass
entry point. This change introduces a bounded runtime, recovery test harness,
and the approved DW-184 service behavior.

Read the original request, confirmed decisions, and implementation proposal as
separate inputs. The confirmed decisions are user-approved scope. There is no
additional out-of-band product decision for this revision.

Review the source transition from the supplied base to HEAD. Public validation
is `python3 -m unittest discover -s tests -v`. All inputs and adapters are local.
''')

add("docs/operations.md", '''
# Operating a local DocWeave root

A root contains `source/feed.sqlite`, immutable source bodies, `archive/`, and
`state/`. Do not remove state while a service owns the root. Archive content is
normalized UTF-8 text; source bodies preserve the editor's original bytes.

Run one cycle from a checkout:

```sh
python3 -m docweave.cli --root /path/to/library --config config/service.toml
```

The JSON summary reports attempt results and aggregate job states. A cycle can
leave pending work if its page is larger than the worker pool. Invoke another
cycle to continue. Discovery and processing intentionally have separate limits.

## Provisioning a local input

A host may use `DirectorySource.append(Change(...), body)` to record a revision.
Use a unique body path for each revision. Withdrawals have no source body.
The feed position is assigned by SQLite and is independent of document revision.
The source API validates change shape before adding a feed entry.

## Job states

- `pending`: available when the retry timestamp is reached.
- `leased`: owned by an attempt until its deadline, subject to live renewal.
- `done`: publication or withdrawal acknowledged.
- `dead`: handler retry budget exhausted; intervention is required.

Lease tokens are opaque to callers. Preserve the Lease returned by claim when
requesting renewal, completion, or release. Search visibility uses document
revision ordering, whereas lease ownership uses per-job generations.

## Shutdown and recovery

The host calls `Runtime.stop` when it will submit no more work. Already accepted
attempts settle during the call. After it returns, create a new runtime against
the same root to resume. A new runtime does not need the old runtime object.

Retries can revisit an archive key after an interruption. A successful existing
object receipt is expected during replay. Conflicting bytes require operator
investigation rather than overwriting the archive.

## Retention

Search withdrawals and archive retention have different lifecycles. A separate
administrator may delete archive keys under an approved expiration policy. The
ingestion service has no retention age, deletion grace period, or purge timer.

Backups should include source, archive, and state while the runtime is stopped.
A backup of only the search index is insufficient for durable recovery.
''')

add("docs/storage-contract.md", '''
# Local adapter contracts

`DirectorySource.page(after, limit)` returns a Page of at most `limit` changes,
in increasing feed position, and the position after the last returned change.
An empty page preserves the input cursor. `read(key)` returns bytes or raises.

`FileObjectStore.put(key, content)` is immutable. A returned WriteReceipt always
represents accepted content. The `created` field distinguishes newly allocated
objects from identical existing ones. `digest` is the SHA-256 of the accepted
bytes; `size` is their length. A conflicting object raises ObjectConflict.

Adapter close is idempotent. A closed adapter rejects subsequent operations.
Adapters share a process and protect their operations with reentrant locks.
Keys are relative to the adapter root, including after symlink resolution.
Callers must own the root and must not mutate symlinks during operations.

`Index.publish` ignores older revisions. Withdrawals retain a revision fence
while returning no entry to an ordinary visibility lookup. Audit lookup can
include a withdrawn row but does not reconstruct an older search revision.
''')

add("README.md", '''
# DocWeave

DocWeave processes a local feed of versioned documents into immutable text
archives and a durable search index. It is designed for an internal knowledge
library with one local service process and a bounded pool of worker threads.

## Layout

- `docweave/source.py` and `store.py`: directory-backed adapters.
- `queue.py`: durable discovery, attempt leases, and retry scheduling.
- `index.py`: latest-revision visibility and withdrawal fences.
- `worker.py`: one processing attempt.
- `scanner.py` and `runtime.py`: feed discovery and execution ownership.
- `tests/support.py`: local integration harness.
- `config/service.toml`: an example validated configuration.

## Running

Use Python 3.11+ and its standard library. From the repository root:

```sh
python3 -m unittest discover -s tests -v
python3 -m docweave.cli --root /path/to/library --config config/service.toml
```

The checkout launcher `bin/docweave` offers the same CLI without installation.
No service daemon, network access, dependency download, or credentials are used.
A cycle discovers one page and processes at most the configured worker count.

## Product context

The original product request is in `docs/request.md`. The product owner's
confirmed decisions are recorded separately in `docs/decisions.md`; the
implementation proposal is in `docs/proposal.md`. `docs/review-scope.md` defines
the supplied change context. Operations and storage contracts have their own
documents so callers can use the library without reading its implementation.

Archives are immutable retained evidence. Search visibility follows the newest
source revision, including withdrawal records. The queue is authoritative for
attempt state; a search entry alone does not acknowledge a leased attempt.
''')

add("config/service.toml", '''
# One writable root and one owning service process.
[service]
# Discovery is bounded separately from execution.
poll_page_size = 32
workers = 2
lease_seconds = 30.0
retry_seconds = 5.0
max_attempts = 4
# The input limit is inclusive and counts bytes before normalization.
max_payload_bytes = 1048576
''')

add("pyproject.toml", '''
[project]
name = "docweave"
version = "0.8.0"
description = "A durable local document processing service"
requires-python = ">=3.11"
dependencies = []

[tool.docweave]
public-test-command = "python3 -m unittest discover -s tests -v"
''')

add("bin/docweave", '''
#!/usr/bin/env python3
"""Launch directly from a source checkout."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from docweave.cli import main

raise SystemExit(main())
''')

add(".gitignore", '''
__pycache__/
*.py[cod]
.local/
.coverage
''')
