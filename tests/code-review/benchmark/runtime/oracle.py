#!/usr/bin/env python3
"""Private semantic probes. Invoke in a fresh interpreter for each source tree."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
import json
from pathlib import Path
import sys
import threading
import traceback
from types import SimpleNamespace

ROOTS = ("R1", "R2", "R3", "R4", "R5", "R6", "R7")
CONTROLS = ("N1", "N2", "N3", "N4", "N5", "N6")


class Violation(AssertionError):
    def __init__(self, message, evidence):
        super().__init__(message)
        self.evidence = evidence


def require(condition, message, **evidence):
    if not condition:
        raise Violation(message, evidence)
    return evidence


def wait(event):
    # This is a deadlock watchdog, never a test of elapsed time or race outcome.
    if not event.wait(10):
        raise RuntimeError("event gate did not progress")


@contextmanager
def local(root, settings=None):
    from docweave.clock import ManualClock
    from docweave.config import Settings
    from docweave.index import Index
    from docweave.queue import Queue
    from docweave.scanner import Scanner
    from docweave.source import DirectorySource
    from docweave.store import FileObjectStore
    from docweave.worker import Worker

    settings = settings or Settings()
    source = DirectorySource(root / "source")
    store = FileObjectStore(root / "archive")
    queue = Queue(root / "jobs.sqlite")
    index = Index(root / "index.sqlite")
    clock = ManualClock(100)
    worker = Worker(queue, source, store, index, settings, clock)
    scanner = Scanner(source, queue, settings)
    try:
        yield SimpleNamespace(source=source, store=store, queue=queue, index=index,
                              clock=clock, worker=worker, scanner=scanner, settings=settings)
    finally:
        source.close()
        store.close()


def document(name="guide", revision=1, tenant="library"):
    from docweave.models import Change
    return Change(tenant, name, revision, "upsert", f"incoming/{tenant}-{name}-{revision}.txt")


def discover(env, change, payload=b"Chapter one\r\n"):
    env.source.append(change, payload)
    env.queue.ingest(env.source.page(env.queue.cursor(), 100))


def lease_ownership(root):
    from docweave.queue import Queue
    queue = Queue(root / "jobs.sqlite")
    change = document()
    queue.enqueue(change)
    first = queue.claim(100, 10, "old")
    started, finish = threading.Event(), threading.Event()
    results = {}

    def late_completion():
        try:
            started.set()
            wait(finish)
            results["accepted"] = queue.complete(first, change.archive_key)
        except BaseException as error:
            results["error"] = repr(error)

    thread = threading.Thread(target=late_completion)
    thread.start()
    try:
        wait(started)
        replacement = queue.claim(111, 10, "new")
        if replacement is None:
            raise RuntimeError("setup failed to reclaim a lease after its deadline")
    finally:
        finish.set()
        thread.join(10)
    if thread.is_alive() or "error" in results:
        raise RuntimeError(f"completion gate failed: {results}")
    row = queue.inspect(change.identity)
    replacement_completed = queue.complete(replacement, change.archive_key)
    return require(
        results["accepted"] is False and row["state"] == "leased"
        and row["token"] == replacement.token and replacement_completed,
        "a stale completion must leave the replacement's lease owned and completable",
        stale_accepted=results["accepted"], state_after_stale=row["state"],
        replacement_owned=row["token"] == replacement.token,
        replacement_completed=replacement_completed,
    )


def shutdown_lifetime(root):
    from docweave.clock import ManualClock
    from docweave.config import Settings
    from docweave.runtime import Runtime
    from docweave.source import DirectorySource
    from docweave.store import FileObjectStore

    entered, release = threading.Event(), threading.Event()
    close_observations = []
    future_box = {}

    class GatedSource(DirectorySource):
        def read(self, key):
            entered.set()
            wait(release)
            return super().read(key)

        def close(self):
            future = future_box.get("future")
            close_observations.append(future is not None and not future.done())
            super().close()
            release.set()

    class DrainAwareExecutor(ThreadPoolExecutor):
        def shutdown(self, wait=True, *, cancel_futures=False):
            # An explicit drain releases the read before joining. A non-draining
            # close releases it only after the real source has become closed.
            if wait:
                release.set()
            return super().shutdown(wait=wait, cancel_futures=cancel_futures)

    source = GatedSource(root / "source")
    store = FileObjectStore(root / "archive")
    runtime = Runtime(root, Settings(workers=1), ManualClock(100),
                      executor_factory=DrainAwareExecutor, source=source, store=store)
    change = document()
    source.append(change, b"accepted work")
    runtime.queue.enqueue(change)
    try:
        future = runtime.submit_one()
        future_box["future"] = future
        wait(entered)
        runtime.stop()
        result = future.result(timeout=10)
        row = runtime.queue.inspect(change.identity)
        with FileObjectStoreView(root / "archive") as reopened:
            retained = reopened.exists(change.archive_key)
        return require(
            not close_observations[0] and result.state == "done"
            and row["state"] == "done" and retained,
            "stop must settle accepted work before closing its adapters",
            source_closed_during_attempt=close_observations[0],
            attempt_state=result.state, detail=result.detail,
            ledger_state=row["state"], archived=retained,
        )
    finally:
        release.set()
        runtime._executor.shutdown(wait=True)
        runtime.stop()


@contextmanager
def FileObjectStoreView(path):
    from docweave.store import FileObjectStore
    store = FileObjectStore(path)
    try:
        yield store
    finally:
        store.close()


def receipt_replay(root):
    from docweave.normalize import normalize
    with local(root) as env:
        change = document()
        discover(env, change)
        content = normalize(env.source.read(change.source_key), env.settings.max_payload_bytes)
        created = env.store.put(change.archive_key, content)
        existing = env.store.put(change.archive_key, content)
        if not created.created or existing.created:
            raise RuntimeError("included store did not produce the documented receipt variants")
        attempt = env.worker.run_once()
        row = env.queue.inspect(change.identity)
        published = env.index.get(change.tenant, change.document)
        return require(
            attempt.state == "done" and row["state"] == "done" and published is not None,
            "an accepted existing-object receipt must allow publication and acknowledgement",
            producer_created=existing.created, attempt_state=attempt.state,
            ledger_state=row["state"], error=row["error"], published=published is not None,
        )


def exact_deadline(root):
    from docweave.queue import Queue
    queue = Queue(root / "jobs.sqlite")
    queue.enqueue(document())
    first = queue.claim(100, 10, "first")
    second = queue.claim(first.expires_at, 10, "second")
    return require(
        second is not None and second.token != first.token and second.attempt == 2,
        "a lease is reclaimable at the exact half-open interval endpoint",
        deadline=first.expires_at, claim_time=110, reclaimed=second is not None,
        attempt=second.attempt if second else None,
    )


def restart_harness(root):
    from tests.support import Harness
    with Harness(root=root) as harness:
        change = harness.seed()
        original = harness.runtime
        original.scanner.poll()
        original.stop()
        resumed = harness.restart()
        error = None
        attempts = []
        try:
            attempts = resumed.run_cycle()
        except RuntimeError as caught:
            error = str(caught)
        row = resumed.queue.inspect(change.identity)
        return require(
            resumed is not original and error is None and row["state"] == "done"
            and any(attempt is not None and attempt.state == "done" for attempt in attempts),
            "the restart helper must reconstruct usable components over persisted work",
            reconstructed=resumed is not original, runtime_error=error,
            persisted_cursor=resumed.queue.cursor(), ledger_state=row["state"],
        )


def withdrawal_retention(root):
    from docweave.models import Change
    with local(root) as env:
        change = document()
        discover(env, change)
        first = env.worker.run_once()
        if first.state != "done":
            raise RuntimeError("initial publication failed")
        archived = env.store.get(change.archive_key)
        withdrawal = Change(change.tenant, change.document, 2, "withdraw")
        env.source.append(withdrawal)
        env.queue.ingest(env.source.page(env.queue.cursor(), 100))
        result = env.worker.run_once()
        visible = env.index.get(change.tenant, change.document)
        exists = env.store.exists(change.archive_key)
        unchanged = exists and env.store.get(change.archive_key) == archived
        return require(
            result.state == "done" and visible is None and unchanged,
            "withdrawal must hide search visibility while retaining prior archive bytes",
            attempt_state=result.state, visible=visible is not None,
            archive_exists=exists, archive_unchanged=unchanged,
        )


def configuration_caller(root):
    from docweave.config import Settings
    path = root / "service.toml"
    path.write_text("[service]\npoll_page_size = 2\nworkers = 1\n")
    settings = Settings.load(path)
    with local(root, settings) as env:
        for number in range(5):
            env.source.append(document(f"page-{number}"), b"text")
        sizes, cursors = [], []
        for _ in range(3):
            sizes.append(env.scanner.poll())
            cursors.append(env.queue.cursor())
        return require(
            sizes == [2, 2, 1] and cursors == [2, 4, 5],
            "the scanner must use the approved page-size configuration on every poll",
            configured_limit=settings.poll_page_size, page_sizes=sizes, cursors=cursors,
        )


def fenced_renewal_and_release(root):
    from docweave.queue import Queue
    queue = Queue(root / "jobs.sqlite")
    change = document()
    queue.enqueue(change)
    first = queue.claim(100, 10, "one")
    second = queue.claim(111, 10, "two")
    stale_renewal = queue.renew(first, 112, 10)
    stale_release = queue.release(first, 112, 5, "late failure", 4)
    live_renewal = queue.renew(second, 112, 10)
    row = queue.inspect(change.identity)
    return require(
        not stale_renewal and not stale_release and live_renewal
        and row["token"] == second.token and row["deadline"] == 122,
        "renewal and retry release already fence generations correctly",
        stale_renewal=stale_renewal, stale_release=stale_release,
        live_renewal=live_renewal, live_deadline=row["deadline"],
    )


def durable_checkpoint(root):
    from docweave.models import Change, Page
    from docweave.queue import Queue
    with local(root) as env:
        changes = [document(f"persist-{number}") for number in range(3)]
        for change in changes:
            env.source.append(change, b"body")
        env.queue.ingest(env.source.page(0, 3))
        reopened = Queue(root / "jobs.sqlite")
        pending = all(reopened.inspect(change.identity)["state"] == "pending" for change in changes)
        extra = document("extra")
        env.source.append(extra, b"extra")
        page = env.source.page(3, 1)
        invalid = Change("library", "invalid", 0, "withdraw")
        rejected = False
        try:
            reopened.ingest(Page(page.changes + (invalid,), 5))
        except ValueError:
            rejected = True
        return require(
            pending and reopened.cursor() == 3 and rejected
            and reopened.inspect(extra.identity) is None,
            "job insertion and cursor advancement already commit or roll back together",
            original_jobs_persisted=pending, cursor=reopened.cursor(),
            invalid_page_rejected=rejected, extra_inserted=reopened.inspect(extra.identity) is not None,
        )


def contained_paths(root):
    from docweave.source import DirectorySource
    from docweave.store import FileObjectStore
    source = DirectorySource(root / "source")
    store = FileObjectStore(root / "archive")
    sibling = root / "archive-other"
    sibling.mkdir()
    outside = root / "outside.txt"
    outside.write_bytes(b"private")
    (source.root / "alias").symlink_to(outside)
    errors = []
    try:
        for action in (lambda: store.put("../archive-other/leak", b"x"),
                       lambda: source.read("alias")):
            try:
                action()
                errors.append(False)
            except ValueError:
                errors.append(True)
        store.put("nested/safe.txt", b"ok")
        return require(
            errors == [True, True] and not (sibling / "leak").exists()
            and store.get("nested/safe.txt") == b"ok",
            "canonical root containment already rejects sibling escapes and stable symlinks",
            rejected=errors, escaped_file_exists=(sibling / "leak").exists(),
        )
    finally:
        source.close()
        store.close()


def immutable_conflicts(root):
    from docweave.errors import ObjectConflict
    with FileObjectStoreView(root / "archive") as store:
        first = store.put("documents/one", b"one")
        same = store.put("documents/one", b"one")
        conflict = False
        try:
            store.put("documents/one", b"different")
        except ObjectConflict:
            conflict = True
        return require(
            first.created and not same.created and same.digest == first.digest
            and conflict and store.get(first.key) == b"one",
            "existing bytes are checked before a successful duplicate receipt is returned",
            new_created=first.created, duplicate_created=same.created,
            collision_rejected=conflict, original_preserved=store.get(first.key) == b"one",
        )


def inclusive_payload_limit(root):
    from docweave.config import Settings
    with local(root, Settings(max_payload_bytes=8)) as env:
        payload = "éééé".encode("utf-8")
        boundary = document("at-limit")
        discover(env, boundary, payload)
        accepted = env.worker.run_once()
        oversized = document("over-limit")
        discover(env, oversized, payload + b"!")
        rejected = env.worker.run_once()
        oversized_row = env.queue.inspect(oversized.identity)
        return require(
            accepted.state == "done" and env.store.get(boundary.archive_key) == payload + b"\n"
            and rejected.state == "retry" and oversized_row["error"] == "PayloadTooLarge",
            "input byte limits are already inclusive and applied before normalization",
            input_bytes=len(payload), output_bytes=len(env.store.get(boundary.archive_key)),
            equal_limit_state=accepted.state, over_limit_error=oversized_row["error"],
        )


def revision_and_namespace_fences(root):
    from docweave.models import Change, Published
    with local(root) as env:
        old, new = document(revision=1), document(revision=2)
        other = document(revision=1, tenant="other-library")
        records = []
        for change, body in ((old, b"old"), (new, b"new"), (other, b"other")):
            receipt = env.store.put(change.archive_key, body)
            records.append(Published(change.tenant, change.document, change.revision,
                                     receipt.key, receipt.digest))
        env.index.publish(records[1])
        ignored = not env.index.publish(records[0])
        env.index.publish(records[2])
        newest = env.index.get(new.tenant, new.document)
        env.index.withdraw(Change(new.tenant, new.document, 3, "withdraw"))
        ignored_after_withdrawal = not env.index.publish(records[1])
        audit = env.index.get(new.tenant, new.document, True)
        keys = [change.archive_key for change in (old, new, other)]
        return require(
            len(set(keys)) == 3 and ignored and newest.revision == 2
            and ignored_after_withdrawal and audit.withdrawn and audit.revision == 3
            and env.index.get(new.tenant, new.document) is None
            and all(env.store.exists(key) for key in keys)
            and env.index.get(other.tenant, other.document).revision == 1,
            "versioned archive names and search revision fences already preserve tenant and ordering semantics",
            unique_keys=len(set(keys)), older_publication_ignored=ignored,
            withdrawal_revision=audit.revision, resurrection_ignored=ignored_after_withdrawal,
            archives_retained=all(env.store.exists(key) for key in keys),
        )


CASES = dict(zip(ROOTS + CONTROLS, (
    lease_ownership, shutdown_lifetime, receipt_replay, exact_deadline,
    restart_harness, withdrawal_retention, configuration_caller,
    fenced_renewal_and_release, durable_checkpoint, contained_paths,
    immutable_conflicts, inclusive_payload_limit, revision_and_namespace_fences,
)))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repository", required=True, type=Path)
    parser.add_argument("--scratch", required=True, type=Path)
    parser.add_argument("--case", required=True, choices=CASES)
    args = parser.parse_args(argv)
    args.scratch.mkdir(parents=True, exist_ok=False)
    sys.path.insert(0, str(args.repository.resolve()))
    try:
        evidence = CASES[args.case](args.scratch)
        result = {"case": args.case, "status": "pass", "evidence": evidence}
        code = 0
    except Violation as error:
        result = {"case": args.case, "status": "violated", "message": str(error),
                  "evidence": error.evidence}
        code = 1
    except BaseException as error:
        result = {"case": args.case, "status": "error", "message": repr(error),
                  "traceback": traceback.format_exc()}
        code = 2
    print(json.dumps(result, sort_keys=True))
    return code


if __name__ == "__main__":
    raise SystemExit(main())
