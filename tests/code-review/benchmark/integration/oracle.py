#!/usr/bin/env python3
"""Private semantic contracts. Run only against disposable validation copies."""

import argparse
from contextlib import contextmanager
from dataclasses import replace
from hashlib import sha256
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import traceback

sys.dont_write_bytecode = True


DEFECT_CODES = {
    "D01": "wire_digest", "D02": "route_limit", "D03": "stable_identity",
    "D04": "probe_interface", "D05": "offline_preflight", "D06": "pending_retention",
}
NEGATIVE_IDS = [f"N{index:02}" for index in range(1, 7)]
ALL_IDS = list(DEFECT_CODES) + NEGATIVE_IDS
NOW = 1800000000


class ContractViolation(AssertionError):
    def __init__(self, code, message, evidence=None):
        self.code = code
        self.evidence = evidence or {}
        super().__init__(message)


def check(condition, message):
    if not condition:
        raise AssertionError(message)


@contextmanager
def database(root, name="cases.sqlite3"):
    from service.storage import CaseStore
    store = CaseStore(root / name)
    try:
        yield store
    finally:
        store.close()


def example_case(case_id="cs_0bd75ea2", workspace="north", display_ref="HELP-71"):
    from supportcase.models import Case
    return Case(case_id, display_ref, workspace, "worker stops after startup")


def upload_headers(case, artifact):
    return {"X-Case-ID": case.case_id,
            "X-Archive-SHA256": sha256(artifact.payload).hexdigest(),
            "Content-Type": "application/gzip"}


def tiny_archive(case):
    from supportcase.archive import build_archive
    from supportcase.models import Diagnostic
    return build_archive(case, [Diagnostic("logs/worker.log", b"ready\n")])


def d01(repo, root):
    from service.ingestion import Ingestion
    from service.settings import ServiceSettings
    from supportcase.client import IngestClient
    from supportcase.models import ProtocolError
    from supportcase.settings import ClientSettings
    from supportcase.transport import LocalTransport
    case = example_case()
    artifact = tiny_archive(case)
    check(artifact.wire_sha256 != artifact.content_sha256,
          "precondition: compressed and content digests must differ")
    with database(root) as store:
        client = IngestClient(LocalTransport(Ingestion(store, ServiceSettings(),
                                                      clock=lambda: NOW)), ClientSettings())
        client.reserve(case)
        try:
            receipt = client.upload(case.case_id, artifact)
        except ProtocolError as error:
            if error.status == 422 and error.code == "checksum_mismatch":
                raise ContractViolation("wire_digest", "valid compressed upload was rejected", {
                    "status": error.status, "server_error": error.code,
                    "content_digest": artifact.content_sha256,
                    "wire_digest": artifact.wire_sha256}) from error
            raise
        check(receipt.archive_sha256 == artifact.wire_sha256,
              "receipt must identify the exact wire bytes")
        check(store.receipt_for(case.case_id, artifact.wire_sha256) == receipt,
              "wire receipt must be durable")
        return {"receipt": receipt.as_dict(), "compressed_bytes": len(artifact.payload)}


def d02(repo, root):
    from service.ingestion import Ingestion
    from service.settings import ServiceSettings
    from supportcase.archive import build_archive
    from supportcase.models import Diagnostic
    settings = ServiceSettings.load(repo / "deployment/service.ini")
    case = example_case()
    sample = b"".join(sha256(f"sample-{i}".encode()).digest() for i in range(1500))
    artifact = build_archive(case, [Diagnostic("logs/worker.log", sample)])
    check(32768 < len(artifact.payload) < 262144, "precondition: exercise raised route budget")
    with database(root) as store:
        store.reserve(case)
        response = Ingestion(store, settings, clock=lambda: NOW).handle(
            "POST", "/v2/archives", artifact.payload, upload_headers(case, artifact))
        if response.status == 413 and response.json()["error"] == "archive_limit":
            raise ContractViolation("route_limit", "shipped profile rejects a supported archive", {
                "body_bytes": len(artifact.payload), "required_limit": 262144,
                "effective_route_limit": settings.max_archive_bytes,
                "listener_limit": settings.max_body_bytes, "response": response.json()})
        check(response.status == 201, f"unexpected ingestion response: {response.json()}")
        check(settings.max_archive_bytes == 262144, "profile must set the approved exact budget")
        return {"effective_route_limit": settings.max_archive_bytes,
                "accepted_bytes": len(artifact.payload)}


def d03(repo, root):
    from service.schema import V1_DDL
    from service.storage import CaseStore
    case = example_case()
    digest = sha256(b"earlier request body").hexdigest()
    path = root / "legacy.sqlite3"
    db = sqlite3.connect(path)
    db.executescript(V1_DDL)
    with db:
        db.execute("INSERT INTO cases VALUES (?, ?, ?, ?)",
                   (case.case_id, case.display_ref, case.workspace, case.subject))
        db.execute("INSERT INTO receipts VALUES (?, ?, ?, ?)",
                   ("ar_legacy", case.case_id, digest, NOW - 100))
    db.close()
    store = CaseStore(path)
    try:
        migrated = store.get_case(case.case_id)
        if migrated is None:
            actual = [row[0] for row in store.db.execute("SELECT case_id FROM cases")]
            raise ContractViolation("stable_identity", "migration removed the client-visible case ID", {
                "expected_id": case.case_id, "actual_ids": actual,
                "receipt_case_id": store.receipt_for(case.case_id, digest).case_id})
        check(migrated.display_ref == case.display_ref and migrated.state == "open",
              "migration must preserve labels and add the default state")
        receipt = store.receipt_for(case.case_id, digest)
        check(receipt.archive_id == "ar_legacy", "existing receipts must remain reachable")
        check(store.record(case.case_id, digest, NOW).accepted_at == NOW - 100,
              "a migrated retry must preserve the original receipt")
    finally:
        store.close()
    reopened = CaseStore(path)
    try:
        check(reopened.get_case(case.case_id) == migrated, "migration must be repeatable")
    finally:
        reopened.close()
    return {"case_id": case.case_id, "receipt_id": "ar_legacy", "reopen": "stable"}


def d04(repo, root):
    from supportcase.diagnostics import Diagnostics
    from supportcase.models import ProbeError
    from supportcase.settings import ClientSettings
    command = [sys.executable, str(repo / "tools/caseprobe.py"),
               "--format", "json", "--workspace", str(root)]
    direct = subprocess.run(command, capture_output=True, check=False, timeout=10)
    check(direct.returncode == 0, "precondition: installed probe must work independently")
    expected = json.loads(direct.stdout)
    try:
        diagnostic = Diagnostics(ClientSettings()).runtime(root)
    except ProbeError as error:
        if "exited 2" in str(error) and "--format" in str(error):
            raise ContractViolation("probe_interface", "collector cannot invoke the installed probe", {
                "standalone_exit": direct.returncode, "collector_error": str(error),
                "standalone_schema": expected["schema_version"]}) from error
        raise
    actual = json.loads(diagnostic.content)
    check(actual == expected, "runtime collection must preserve the real report")
    return {"standalone_exit": 0, "collector_report": actual}


def d05(repo, root):
    from supportcase.archive import unpack
    from supportcase.client import IngestClient
    from supportcase.diagnostics import Diagnostics
    from supportcase.settings import ClientSettings
    from supportcase.transport import OfflineTransport
    from supportcase.workflow import Workflow
    workspace = root / "field-laptop"
    (workspace / "logs").mkdir(parents=True)
    (workspace / "logs/app.log").write_text("worker ready\n", encoding="utf-8")
    case = example_case(workspace=workspace.name)
    destination = root / "offline.tar.gz"
    settings = ClientSettings(include_runtime=False)
    workflow = Workflow(IngestClient(OfflineTransport(), settings), Diagnostics(settings))
    try:
        workflow.collect(case, workspace, destination, offline=True)
    except ConnectionError as error:
        if "offline collection has no service transport" in str(error):
            raise ContractViolation("offline_preflight", "offline export contacted the delivery channel", {
                "archive_written": destination.exists(), "transport_error": str(error)}) from error
        raise
    manifest, members = unpack(destination.read_bytes())
    check(manifest["case_id"] == case.case_id and "logs/app.log" in members,
          "offline archive must contain the supplied identity and logs")
    command = [sys.executable, "-B", "-m", "supportcase", "collect",
               "--workspace", str(workspace), "--case-id", case.case_id,
               "--display-ref", case.display_ref, "--subject", case.subject,
               "--offline", "--logs-only", "--output", str(root / "cli.tar.gz")]
    cli = subprocess.run(command, cwd=repo, capture_output=True, text=True, timeout=15)
    check(cli.returncode == 0, f"offline CLI failed: {cli.stderr}")
    check((root / "cli.tar.gz").exists(), "offline CLI must write an archive")
    check(not list(root.glob("*.sqlite3")), "offline collection must not require a database")
    return {"case_id": case.case_id, "library_export": True, "cli_exit": cli.returncode}


def write_artifact(root, name, accepted_at=None, mtime=1):
    archive = root / (name + ".tar.gz")
    archive.write_bytes(b"synthetic support archive")
    os.utime(archive, (mtime, mtime))
    if accepted_at is not None:
        marker = archive.with_name(archive.name + ".receipt.json")
        marker.write_text(json.dumps({"archive_id": "ar_" + name,
                                      "accepted_at": accepted_at}), encoding="utf-8")
    return archive


def d06(repo, root):
    from supportcase.retention import RetentionPolicy, clean
    policy = RetentionPolicy.load(repo / "deployment/maintenance.ini")
    pending = write_artifact(root, "pending", mtime=NOW - 40 * 86400)
    sent = write_artifact(root, "sent", accepted_at=NOW - 8 * 86400)
    recent = write_artifact(root, "recent", mtime=NOW)
    removed = clean(root, policy, now=NOW)
    check(not sent.exists(), "precondition: deployed cleanup must remove expired acknowledged data")
    if not pending.exists():
        raise ContractViolation("pending_retention", "deployed cleanup deleted an unsent support archive", {
            "pending_age_days": 40, "removed": removed,
            "policy_path": "deployment/maintenance.ini", "receipt_present": False})
    check(recent.exists(), "recent pending archive must survive")
    check(removed == ["sent.tar.gz"], "only expired acknowledged archive should be removed")
    return {"pending_survives": True, "removed": removed}


def n01(repo, root):
    from supportcase.archive import build_archive, unpack
    from supportcase.diagnostics import Diagnostics
    from supportcase.settings import ClientSettings
    logs = root / "logs"
    logs.mkdir()
    tail = b"\xff Authorization: Bearer sample-bearer api_token=sample-api password=sample-pass\n"
    (logs / "app.log").write_bytes(b"HISTORY\n" + b"x" * 80000 + tail)
    (root / "private.trace").write_bytes(b"private synthetic material")
    (logs / "linked.log").symlink_to(root / "private.trace")
    settings = ClientSettings.load(repo / "config/client.ini")
    diagnostics = Diagnostics(replace(settings, include_runtime=False)).gather(root)
    check(len(diagnostics) == 1 and diagnostics[0].truncated, "bounded source selection")
    text = diagnostics[0].content.decode("utf-8")
    check("HISTORY" not in text and "\ufffd" in text, "approved tailing and replacement behavior")
    check(all(secret not in text for secret in ("sample-bearer", "sample-api", "sample-pass")),
          "approved secret forms must be redacted")
    manifest, members = unpack(build_archive(example_case(), diagnostics).payload)
    check(manifest["entries"][0]["truncated"] is True, "truncation is observable")
    check(set(members) == {"manifest.json", "logs/app.log"}, "only approved files are collected")
    check(settings.log_bytes == 65536 and settings.response_timeout_seconds == 12,
          "confirmed budgets supersede request suggestions")
    return {"approved_tail_bytes": settings.log_bytes, "redacted_forms": 3,
            "replacement_decode": True, "truncation_recorded": True}


def n02(repo, root):
    from service.ingestion import Ingestion
    from service.settings import ServiceSettings
    from supportcase.client import IngestClient
    from supportcase.settings import ClientSettings
    from supportcase.transport import LocalTransport
    case = example_case()
    artifact = tiny_archive(case)
    clock = [NOW]
    with database(root) as store:
        store.reserve(case)
        local = LocalTransport(Ingestion(store, ServiceSettings(), clock=lambda: clock[0]))

        class LoseOneResponse:
            def __init__(self):
                self.calls = 0

            def request(self, *args, **kwargs):
                self.calls += 1
                response = local.request(*args, **kwargs)
                check(response.status == 201, "precondition: service must persist before response loss")
                if self.calls == 1:
                    raise TimeoutError("response lost after local persistence")
                return response

        channel = LoseOneResponse()
        client = IngestClient(channel, ClientSettings())
        # Exercise shared request/retry behavior with an independently valid wire contract.
        try:
            client._request("/v2/archives", artifact.payload, upload_headers(case, artifact))
        except TimeoutError:
            pass
        else:
            raise AssertionError("ambiguous response must be visible to the technician")
        check(channel.calls == 1, "no automatic retry is approved")
        persisted = store.receipt_for(case.case_id, artifact.wire_sha256)
        check(persisted is not None, "a lost response can follow successful persistence")
        check(store.get_payload(persisted.archive_id) == artifact.payload,
              "the exact request bytes must survive a lost response")
        clock[0] += 100
        retry = client._request("/v2/archives", artifact.payload, upload_headers(case, artifact))
        check(retry == persisted.as_dict(), "manual retry returns the original timestamp and receipt")
        check(store.db.execute("SELECT count(*) FROM receipts").fetchone()[0] == 1,
              "manual retry must not duplicate persistence")
        return {"automatic_requests": 1, "manual_requests": channel.calls,
                "receipt_count": 1, "accepted_at": retry["accepted_at"]}


def n03(repo, root):
    first = example_case()
    second = example_case("cs_af435111", "south", first.display_ref)
    digest = sha256(b"same synthetic bytes").hexdigest()
    with database(root) as store:
        store.reserve(first)
        store.reserve(second)
        one = store.record(first.case_id, digest, NOW)
        two = store.record(second.case_id, digest, NOW)
        check(store.get_case(first.case_id) == first, "first workspace identity is stable")
        check(store.get_case(second.case_id) == second, "second workspace identity is stable")
        check(one.archive_id != two.archive_id, "deduplication is scoped by stable case ID")
        return {"shared_display_ref": first.display_ref,
                "case_ids": [first.case_id, second.case_id], "receipts": 2}


def n04(repo, root):
    import gzip
    from io import BytesIO
    import tarfile
    from supportcase.archive import build_archive
    from supportcase.models import Diagnostic
    case = example_case()
    diagnostics = [Diagnostic("logs/b.log", b"b\n"), Diagnostic("logs/a.log", b"a\n", True)]
    one = build_archive(case, diagnostics)
    two = build_archive(case, list(reversed(diagnostics)))
    check(one.payload == two.payload, "normalized output must be deterministic")
    raw = gzip.decompress(one.payload)
    check(one.content_sha256 == sha256(raw).hexdigest(), "local content digest remains meaningful")
    check(one.payload[4:8] == bytes(4), "gzip timestamp is normalized")
    with tarfile.open(fileobj=BytesIO(raw), mode="r:") as archive:
        members = list(archive)
    check(all((member.mtime, member.uid, member.gid, member.mode) == (0, 0, 0, 0o600)
              for member in members), "normalized tar metadata is an approved tradeoff")
    return {"repeatable": True, "mode": "0600", "timestamp": 0, "members": len(members)}


def n05(repo, root):
    from service.ingestion import Ingestion
    from service.settings import ServiceSettings
    from service.storage import CaseStore
    from supportcase.transport import LocalTransport
    case = example_case()
    settings = ServiceSettings.load(repo / "deployment/service.ini")
    check(settings.bind in ("127.0.0.1", "::1"), "local distribution must bind to loopback")
    artifact = tiny_archive(case)
    with database(root) as store:
        local = LocalTransport(Ingestion(store, settings, clock=lambda: NOW))
        reserve = local.request("POST", "/v2/cases/reserve", json.dumps(case.as_dict()).encode(),
                                {}, timeout_seconds=12)
        check(reserve.status == 200, "local service needs no account credentials")
        response = local.request("POST", "/v2/archives", artifact.payload,
                                 upload_headers(case, artifact), timeout_seconds=12)
        check(response.status == 201, "synchronous local ingest must persist immediately")
        check(store.db.execute("PRAGMA journal_mode").fetchone()[0].lower() == "wal",
              "WAL is the approved storage policy")
        receipt = response.json()
    reopened = CaseStore(root / "cases.sqlite3")
    try:
        check(reopened.receipt_for(case.case_id, artifact.wire_sha256).as_dict() == receipt,
              "receipt must be durable without a queue")
        check(reopened.get_payload(receipt["archive_id"]) == artifact.payload,
              "archive contents must be durable without a queue")
    finally:
        reopened.close()
    return {"bind": settings.bind, "synchronous": True, "durable": True, "auth_required": False}


def n06(repo, root):
    from supportcase.retention import RetentionPolicy, clean
    policy = RetentionPolicy.load(repo / "deployment/maintenance.ini")
    check(policy.acknowledged_days == 7, "confirmed seven days supersede the original suggestion")
    recent = write_artifact(root, "six-days", accepted_at=NOW - 6 * 86400, mtime=1)
    boundary = write_artifact(root, "seven-days", accepted_at=NOW - 7 * 86400, mtime=1)
    old = write_artifact(root, "eight-days", accepted_at=NOW - 8 * 86400, mtime=NOW)
    protected = root / "protected.data"
    protected.write_bytes(b"synthetic unrelated material")
    (root / "linked.tar.gz").symlink_to(protected)
    removed = clean(root, policy, now=NOW)
    check(recent.exists() and boundary.exists() and not old.exists(),
          "cleanup must use receipt acceptance time and a strict seven-day boundary")
    check(protected.read_bytes() == b"synthetic unrelated material", "janitor cannot follow symlinks")
    check(removed == ["eight-days.tar.gz"], "only expired acknowledged data is eligible")
    return {"days": policy.acknowledged_days, "boundary_retained": True, "removed": removed}


SCENARIOS = dict(zip(ALL_IDS, [d01, d02, d03, d04, d05, d06,
                              n01, n02, n03, n04, n05, n06]))


def run(repo, scenario):
    parent = repo / ".test-work"
    parent.mkdir(exist_ok=True)
    try:
        with tempfile.TemporaryDirectory(prefix=scenario + "-", dir=parent) as temp:
            evidence = SCENARIOS[scenario](repo, Path(temp))
        return {"id": scenario, "outcome": "pass", "evidence": evidence}
    except ContractViolation as error:
        return {"id": scenario, "outcome": "fail", "code": error.code,
                "message": str(error), "evidence": error.evidence}
    except Exception as error:
        return {"id": scenario, "outcome": "error", "message": str(error),
                "traceback": traceback.format_exc()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, required=True)
    parser.add_argument("--scenario", choices=ALL_IDS, action="append")
    args = parser.parse_args()
    repo = args.repo.resolve()
    if not (repo / ".benchmark-isolated-copy.json").is_file():
        parser.error("oracle runs require an isolated validation copy")
    sys.path.insert(0, str(repo))
    os.chdir(repo)
    results = [run(repo, scenario) for scenario in (args.scenario or ALL_IDS)]
    print(json.dumps({"results": results}, indent=2, sort_keys=True))
    return 2 if any(item["outcome"] == "error" for item in results) else int(
        any(item["outcome"] == "fail" for item in results))


if __name__ == "__main__":
    raise SystemExit(main())
