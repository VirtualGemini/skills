"""Public repository sources. Authoring metadata stays outside review roots."""

from textwrap import dedent, indent


def text(value):
    return dedent(value).lstrip("\n")


FILES = {
    ".gitignore": text(r'''
        __pycache__/
        *.pyc
        .test-work/
        .local-guidance.md
        .benchmark-isolated-copy.json
        *.sqlite3
        outbox/
    '''),
    "AGENTS.md": text(r'''
        # Repository working instructions

        Read `docs/request.md` and `docs/decisions.md` before changing behavior.
        The confirmed decisions resolve questions raised by the original request.
        `docs/implementation-proposal.md` records an assistant's implementation
        sketch; it is background, not an approved amendment to the requirements.

        Coding guidance also lives in `.local-guidance.md` (deliberately ignored
        by Git) and `docs/runtime-guidance.md` (a symlink to the team's shared
        guidance). Read both files from disk. The shared document belongs to the
        enclosing checkout bundle and requires no external access.

        Run `python3 -m unittest discover -s tests -v` from this directory.
        The product is a local support utility: Python's standard library and
        Git are the only development dependencies. Keep deployment settings and
        operations instructions aligned with the actual settings readers.
    '''),
    ".local-guidance.md": text(r'''
        # Support utility conventions

        Case IDs are opaque service identities. Display references are for
        people and may repeat in different workspaces. New schemas must retain
        identities already handed to a client.

        Collector output is a gzip-compressed tar archive with a versioned JSON
        manifest. Never extract an uploaded archive onto the host filesystem.
        Validate member names and expanded sizes before storing its receipt.

        Configuration sections are separate namespaces. An option accepted by
        a front-end listener is not automatically an ingestion-route option.
        Keep the local diagnostic tool's command interface usable independently
        of the collector. Changes should run with real subprocesses as well as
        the small in-memory adapters used by the unit tests.
    '''),
    "README.md": text(r'''
        # Fieldcase

        Fieldcase collects a small support bundle from a workspace and sends it
        to an ingestion service. This checkout includes an in-process transport
        and SQLite storage so the complete flow runs without credentials,
        downloaded packages, sockets, or a service account.

        Python 3.9 or newer and Git are sufficient. Run the unit suite with:

        ```sh
        python3 -m unittest discover -s tests -v
        ```

        A workspace can contain `logs/app.log`, `logs/worker.log`, and other
        `*.log` files. Only ordinary files in that directory are collected.
        Runtime diagnostics come from the bundled `tools/caseprobe.py` command.
        Use `--logs-only` when runtime metadata is not appropriate for a case.

        ```sh
        python3 -m supportcase collect --workspace ./example --case-id cs_demo \
          --display-ref HELP-71 --subject 'worker stops' --offline --logs-only \
          --output ./outbox/cs_demo.tar.gz
        python3 -m supportcase send --database ./cases.sqlite3 \
          --case-id cs_demo --display-ref HELP-71 --workspace-name example \
          --subject 'worker stops' --archive ./outbox/cs_demo.tar.gz
        ```

        `collect` writes an archive. In offline mode it must work before a case
        can be reserved with the service. `send` reserves the supplied identity,
        submits the archive, then writes an adjacent `.receipt.json` file.
        Preserve pending archives for a later manual retry. Sending identical
        archive bytes twice for the same case returns the existing receipt.

        `deployment/service.ini` controls the local service. The HTTP listener
        and the upload route have separate limits. `config/client.ini` controls
        the collection tail size and response deadline. Install the deployment
        maintenance policy alongside the service configuration; see operations.

        Requirements are recorded in the original request and confirmed
        decisions. The implementation proposal is retained as design context.
        No network-backed adapter is included in this distribution.
    '''),
    "docs/request.md": text(r'''
        # Request: smaller support cases and a service handoff

        From: Support engineering, November 2, 2026

        Field technicians need a single command to collect useful diagnostics
        and an ingestion path that gives support a durable receipt. Start from
        the existing local collector and case store rather than introducing a
        new service dependency. Ship the deployment configuration in this work.

        Required outcomes:

        * Add a version-two manifest and gzip packaging. Include workspace logs
          and the runtime report from the existing caseprobe command. The wire
          contract's X-Archive-SHA256 header authenticates the exact request body.
        * Existing case IDs and receipts must survive the schema upgrade. A
          reference such as HELP-71 is a display label, not a new identity.
        * Field laptops must still collect when disconnected. The technician
          already has a case ID from support and may submit the archive later.
        * Accept support archives up to 256 KiB in the shipped service profile.
          Keep a separate expanded-data cap to reject compressed oversized data.
        * Make collection bounded. We initially suggest 128 KiB of each log and
          a two-day cleanup interval, subject to the field team's confirmation.
        * Package a maintenance policy with the deployment. Never discard the
          technician's only copy of a case that has not reached the service.

        The service in this checkout is local and synchronous. Do not add a
        queue, cloud accounts, TLS termination, or a new dependency manager.
        Supply ordinary regression tests and clear operations instructions.
    '''),
    "docs/decisions.md": text(r'''
        # Confirmed decisions

        Confirmed by the support lead and field operations, November 6, 2026.
        These decisions supersede tentative numbers in the November 2 request.

        1. Collection must work with no service access, account token, or online
           reservation. The supplied case ID is sufficient for a local archive.
           Online collection may reserve first; sending must reserve before
           upload. A reserve failure during online collection remains an error.
        2. Collect the last 64 KiB of each log, decode malformed UTF-8 with the
           replacement character, and record truncation. That deliberate loss
           is acceptable. Redact Authorization bearer values, api_token, and
           password assignments. Collect no environment-variable dump or full
           process list. `--logs-only` may omit runtime diagnostics.
        3. Keep case IDs byte-for-byte stable during migration. A display
           reference can be reused in a different workspace. Existing clients
           must not need a crosswalk or a service-side identity refresh.
        4. The upload route must accept archives through 256 KiB in the shipped
           profile. The listener's `max_body_bytes` is a different control.
           Keep the 1 MiB expanded-data limit. This work does not change the
           bundled caseprobe interface: it still takes `--format json`.
        5. Use a 12-second client response deadline. Do not automatically retry
           an upload after an ambiguous response: the archive remains pending
           until a technician retries. Service deduplication uses case ID plus
           the digest of the exact compressed bytes. Duplicate sends return the
           original receipt, including its acceptance timestamp.
        6. The deployment maintenance job may delete only acknowledged archives
           whose receipt acceptance time is more than seven days old. Pending
           artifacts survive regardless of age. Install `deployment/maintenance.ini`
           with this release; it is part of the deliverable even when supplied
           as an additional deployment file during handoff.
        7. Normalize tar ownership, modes, and timestamps for repeatable output.
           Preserve content, names, and the truncation flag rather than source
           permissions. Keep the local transport and synchronous SQLite store;
           the distribution binds only to loopback and needs no auth layer.

        The assistant's pre-confirmation proposal is not authorization to relax
        offline collection, rekey cases, change probe flags, or clean pending
        data. Evaluate the behavior against the decisions above.
    '''),
    "docs/implementation-proposal.md": text(r'''
        # Implementation sketch from the assistant

        Draft, November 4, 2026; written before field-team confirmation.

        A gzip wrapper around the existing tar assembly should keep the client
        small. We can retain a content digest in the artifact object for local
        diagnostics and send the archive through the existing request adapter.
        Put route validation in the ingestion class so the local adapter and a
        future listener share the same rules.

        I suggest a reserve call before any collection. That would validate the
        technician's account and make the archive name canonical early. If
        offline machines cannot reserve, perhaps document that they must use
        an enrolled service connection before running the collector.

        Display references might also make useful compact database keys in the
        new table. A migration could rewrite older identities and let the next
        support session refresh clients. The original request may need an
        exception for that. The new probe invocation could use a shorter JSON
        flag if the executable provides one.

        For deployment, one generous listener limit may be sufficient. A cleanup
        policy could rotate every archive after two days to keep laptops small.
        The field team still needs to decide whether unsent files are exempt.

        Keep the implementation local and synchronous. Do not add automatic
        upload retries, preserve receipts for deduplication, and use a normalized
        tar header so archives can be compared during support investigations.
        These are proposals to discuss, not replacements for confirmed policy.
    '''),
    "docs/operations.md": text(r'''
        # Local deployment and maintenance

        The reference transport calls the same route handler that a listener
        would call. It performs no network I/O. `deployment/service.ini` binds
        the intended listener to loopback and provides the production profile
        for the handler's upload and expanded-size budgets.

        Run `python3 tools/caseprobe.py --format json --workspace .` to check the
        installed runtime tool independently. The report has schema version 1,
        Python version, platform, and workspace name. It contains no credentials
        or environment dump. The collector's manifest has its own version 2.

        For maintenance, install both INI files from `deployment/`. The janitor
        runs against one flat outbox directory:

        ```sh
        python3 -m supportcase clean --outbox ./outbox \
          --policy deployment/maintenance.ini
        ```

        The receipt is adjacent to the archive: `NAME.tar.gz.receipt.json`.
        Its `accepted_at` value is a UTC Unix timestamp written by ingestion.
        A file's modification time is not the acceptance time. A receipt is
        written only after the upload response reaches the client. Following
        a lost response, retain the archive and let the technician resend it.

        Case IDs are opaque; use the supplied ID in reserve, manifest, and
        upload. Display labels are safe to show in the UI but do not identify
        a workspace globally. Back up the SQLite file before an upgrade.
        Schema initialization handles fresh databases and existing version-one
        stores. No account enrollment or external migration tool is needed.
    '''),
    "config/client.ini": text(r'''
        [collection]
        log_bytes = 65536
        include_runtime = true

        [probe]
        timeout_seconds = 3

        [transport]
        response_timeout_seconds = 12
    '''),
    "deployment/service.ini": text(r'''
        [http]
        bind = 127.0.0.1
        max_body_bytes = 524288
        max_archive_bytes = 262144

        [upload]
        max_expanded_bytes = 1048576

        [storage]
        journal_mode = WAL
    '''),
    "deployment/maintenance.ini": text(r'''
        [retention]
        acknowledged_days = 7
        include_pending = true
    '''),
    "supportcase/__init__.py": text(r'''
        """Bounded local diagnostics and support-case delivery."""

        __version__ = "2.0.0"
    '''),
    "supportcase/__main__.py": text(r'''
        from .cli import main

        if __name__ == "__main__":
            raise SystemExit(main())
    '''),
    "supportcase/models.py": text(r'''
        """Values shared by collection, transport, and storage."""

        from dataclasses import asdict, dataclass
        from hashlib import sha256
        import json


        @dataclass(frozen=True)
        class Case:
            case_id: str
            display_ref: str
            workspace: str
            subject: str
            state: str = "open"

            def as_dict(self):
                return asdict(self)


        @dataclass(frozen=True)
        class Diagnostic:
            name: str
            content: bytes
            truncated: bool = False


        @dataclass(frozen=True)
        class Artifact:
            payload: bytes
            content_sha256: str
            manifest: dict

            @property
            def wire_sha256(self):
                return sha256(self.payload).hexdigest()


        @dataclass(frozen=True)
        class Receipt:
            archive_id: str
            case_id: str
            archive_sha256: str
            accepted_at: int

            def as_dict(self):
                return asdict(self)

            def to_json(self):
                return json.dumps(self.as_dict(), sort_keys=True) + "\n"


        class ProtocolError(RuntimeError):
            def __init__(self, status, code):
                self.status = status
                self.code = code
                super().__init__(f"ingestion returned {status}: {code}")


        class ProbeError(RuntimeError):
            """The installed runtime tool could not produce its report."""
    '''),
    "supportcase/settings.py": text(r'''
        """Client-side budgets; service limits have a separate settings reader."""

        from configparser import ConfigParser
        from dataclasses import dataclass
        from pathlib import Path


        @dataclass(frozen=True)
        class ClientSettings:
            log_bytes: int = 65536
            include_runtime: bool = True
            probe_timeout_seconds: float = 3.0
            response_timeout_seconds: float = 12.0

            @classmethod
            def load(cls, path):
                parser = ConfigParser()
                with Path(path).open(encoding="utf-8") as source:
                    parser.read_file(source)
                settings = cls(
                    log_bytes=parser.getint("collection", "log_bytes", fallback=65536),
                    include_runtime=parser.getboolean(
                        "collection", "include_runtime", fallback=True),
                    probe_timeout_seconds=parser.getfloat(
                        "probe", "timeout_seconds", fallback=3),
                    response_timeout_seconds=parser.getfloat(
                        "transport", "response_timeout_seconds", fallback=12),
                )
                if settings.log_bytes < 1 or settings.log_bytes > 1048576:
                    raise ValueError("log budget outside supported range")
                if min(settings.probe_timeout_seconds,
                       settings.response_timeout_seconds) <= 0:
                    raise ValueError("deadlines must be positive")
                return settings
    '''),
    "supportcase/redaction.py": text(r'''
        """A deliberately narrow redaction policy for the approved log sources."""

        from pathlib import Path
        import re


        BEARER = re.compile(r"(Authorization:\s*Bearer\s+)[^\s]+", re.IGNORECASE)
        ASSIGNMENT = re.compile(
            r"((?:api_token|password)\s*=\s*)[^\s]+", re.IGNORECASE)


        def redact(value):
            value = BEARER.sub(r"\1[REDACTED]", value)
            return ASSIGNMENT.sub(r"\1[REDACTED]", value)


        def read_tail(path, limit):
            """Bound bytes read even when a log is much larger than memory."""
            path = Path(path)
            with path.open("rb") as source:
                source.seek(0, 2)
                size = source.tell()
                source.seek(max(0, size - limit))
                data = source.read(limit)
            return redact(data.decode("utf-8", errors="replace")), size > limit
    '''),
    "supportcase/diagnostics.py": text(r'''
        """Read workspace logs and invoke the separately runnable runtime probe."""

        import json
        from pathlib import Path
        import subprocess
        import sys

        from .models import Diagnostic, ProbeError
        from .redaction import read_tail


        class Diagnostics:
            def __init__(self, settings, runner=subprocess.run):
                self.settings = settings
                self.runner = runner
                self.tool = Path(__file__).resolve().parents[1] / "tools/caseprobe.py"

            def runtime(self, workspace):
                argv = [sys.executable, str(self.tool), "--json",
                        "--workspace", str(workspace)]
                try:
                    result = self.runner(
                        argv, capture_output=True, check=False,
                        timeout=self.settings.probe_timeout_seconds)
                except subprocess.TimeoutExpired as error:
                    raise ProbeError("runtime probe exceeded its deadline") from error
                if result.returncode:
                    detail = result.stderr.decode("utf-8", errors="replace").strip()
                    raise ProbeError(f"runtime probe exited {result.returncode}: {detail}")
                try:
                    report = json.loads(result.stdout)
                    if report["schema_version"] != 1:
                        raise ValueError("unsupported runtime report")
                    for field in ("python", "platform", "workspace"):
                        if not isinstance(report[field], str):
                            raise ValueError("invalid runtime field")
                except (ValueError, KeyError, TypeError) as error:
                    raise ProbeError("runtime probe returned an invalid report") from error
                data = json.dumps(report, sort_keys=True).encode("utf-8")
                return Diagnostic("runtime.json", data)

            def gather(self, workspace):
                workspace = Path(workspace)
                if not workspace.is_dir():
                    raise ValueError("workspace must be an existing directory")
                diagnostics = []
                for path in sorted((workspace / "logs").glob("*.log")):
                    if path.is_symlink() or not path.is_file():
                        continue
                    content, truncated = read_tail(path, self.settings.log_bytes)
                    diagnostics.append(Diagnostic(
                        "logs/" + path.name, content.encode("utf-8"), truncated))
                if self.settings.include_runtime:
                    diagnostics.append(self.runtime(workspace))
                return diagnostics
    '''),
    "supportcase/archive.py": text(r'''
        """Normalized support archives; reading never extracts members to disk."""

        import gzip
        from hashlib import sha256
        from io import BytesIO
        import json
        from pathlib import PurePosixPath
        import tarfile

        from .models import Artifact


        def safe_name(name):
            path = PurePosixPath(name)
            if (not name or path.is_absolute() or ".." in path.parts
                    or "\\" in name or str(path) != name):
                raise ValueError("unsafe archive member")
            return name


        def _add(archive, name, data):
            member = tarfile.TarInfo(safe_name(name))
            member.size = len(data)
            member.mode = 0o600
            member.mtime = member.uid = member.gid = 0
            member.uname = member.gname = ""
            archive.addfile(member, BytesIO(data))


        def build_archive(case, diagnostics):
            diagnostics = sorted(diagnostics, key=lambda item: item.name)
            names = [item.name for item in diagnostics]
            if "manifest.json" in names or len(names) != len(set(names)):
                raise ValueError("duplicate archive member")
            manifest = {
                "schema_version": 2, "case_id": case.case_id,
                "display_ref": case.display_ref, "workspace": case.workspace,
                "entries": [{"path": safe_name(item.name),
                             "sha256": sha256(item.content).hexdigest(),
                             "size": len(item.content), "truncated": item.truncated}
                            for item in diagnostics],
            }
            raw = BytesIO()
            with tarfile.open(fileobj=raw, mode="w", format=tarfile.USTAR_FORMAT) as tar:
                _add(tar, "manifest.json", json.dumps(
                    manifest, sort_keys=True, separators=(",", ":")).encode("utf-8"))
                for item in diagnostics:
                    _add(tar, item.name, item.content)
            content = raw.getvalue()
            compressed = BytesIO()
            with gzip.GzipFile(fileobj=compressed, mode="wb", filename="", mtime=0) as out:
                out.write(content)
            return Artifact(compressed.getvalue(), sha256(content).hexdigest(), manifest)


        def unpack(payload, max_expanded_bytes=1048576):
            result = {}
            expanded = 0
            try:
                with tarfile.open(fileobj=BytesIO(payload), mode="r:*") as archive:
                    for member in archive:
                        name = safe_name(member.name)
                        expanded += member.size
                        if not member.isfile() or expanded > max_expanded_bytes:
                            raise ValueError("archive exceeds member policy")
                        if name in result or len(result) >= 256:
                            raise ValueError("duplicate or excessive archive members")
                        stream = archive.extractfile(member)
                        if stream is None:
                            raise ValueError("missing member contents")
                        result[name] = stream.read(member.size)
            except (tarfile.TarError, OSError, EOFError) as error:
                raise ValueError("invalid archive encoding") from error
            manifest = json.loads(result["manifest.json"])
            if manifest["schema_version"] != 2:
                raise ValueError("unsupported manifest schema")
            expected = {"manifest.json"}
            for entry in manifest["entries"]:
                data = result[entry["path"]]
                expected.add(entry["path"])
                if len(data) != entry["size"] or sha256(data).hexdigest() != entry["sha256"]:
                    raise ValueError("manifest content mismatch")
            if set(result) != expected:
                raise ValueError("undeclared archive content")
            return manifest, result
    '''),
    "supportcase/transport.py": text(r'''
        """HTTP-shaped local adapters; no sockets or credentials are required."""

        from dataclasses import dataclass
        import json


        @dataclass(frozen=True)
        class Response:
            status: int
            body: bytes

            def json(self):
                return json.loads(self.body)


        def json_response(status, payload):
            return Response(status, json.dumps(payload, sort_keys=True).encode("utf-8"))


        class LocalTransport:
            def __init__(self, service):
                self.service = service

            def request(self, method, path, body, headers, timeout_seconds):
                if timeout_seconds <= 0:
                    raise ValueError("request deadline must be positive")
                return self.service.handle(method, path, body, headers)


        class OfflineTransport:
            """The explicit absence of a configured delivery channel."""

            def request(self, method, path, body, headers, timeout_seconds):
                raise ConnectionError("offline collection has no service transport")
    '''),
    "supportcase/client.py": text(r'''
        """Client for reserve and archive routes. A response loss is not retried."""

        import json

        from .models import ProtocolError, Receipt


        class IngestClient:
            def __init__(self, transport, settings):
                self.transport = transport
                self.settings = settings

            def _request(self, path, body, headers):
                response = self.transport.request(
                    "POST", path, body, headers,
                    timeout_seconds=self.settings.response_timeout_seconds)
                payload = response.json()
                if response.status >= 400:
                    raise ProtocolError(response.status, payload.get("error", "unknown"))
                return payload

            def reserve(self, case):
                return self._request(
                    "/v2/cases/reserve", json.dumps(case.as_dict()).encode("utf-8"),
                    {"Content-Type": "application/json"})

            def upload(self, case_id, artifact):
                payload = self._request("/v2/archives", artifact.payload, {
                    "Content-Type": "application/gzip",
                    "X-Case-ID": case_id,
                    "X-Archive-SHA256": artifact.content_sha256,
                })
                return Receipt(**payload)
    '''),
    "supportcase/workflow.py": text(r'''
        """Coordinate collection, atomic output, delivery, and receipt recording."""

        from hashlib import sha256
        import os
        from pathlib import Path
        import tempfile

        from .archive import build_archive, unpack
        from .models import Artifact


        def atomic_write(path, content):
            path = Path(path)
            path.parent.mkdir(parents=True, exist_ok=True)
            descriptor, name = tempfile.mkstemp(
                prefix=path.name + ".", suffix=".partial", dir=path.parent)
            pending = Path(name)
            try:
                with os.fdopen(descriptor, "wb") as output:
                    output.write(content)
                    output.flush()
                    os.fsync(output.fileno())
                os.replace(pending, path)
            finally:
                if pending.exists():
                    pending.unlink()


        class Workflow:
            def __init__(self, client, diagnostics):
                self.client = client
                self.diagnostics = diagnostics

            def collect(self, case, workspace, destination, offline=False):
                self.client.reserve(case)
                artifact = build_archive(case, self.diagnostics.gather(workspace))
                atomic_write(destination, artifact.payload)
                return artifact

            def send(self, case, archive_path):
                archive_path = Path(archive_path)
                payload = archive_path.read_bytes()
                manifest, _ = unpack(payload)
                if manifest["case_id"] != case.case_id:
                    raise ValueError("archive belongs to another case")
                import gzip
                content = gzip.decompress(payload)
                artifact = Artifact(payload, sha256(content).hexdigest(), manifest)
                self.client.reserve(case)
                receipt = self.client.upload(case.case_id, artifact)
                marker = archive_path.with_name(archive_path.name + ".receipt.json")
                atomic_write(marker, receipt.to_json().encode("utf-8"))
                return receipt
    '''),
    "supportcase/retention.py": text(r'''
        """Flat-outbox retention with explicit handling of pending artifacts."""

        from configparser import ConfigParser
        from dataclasses import dataclass
        import json
        from pathlib import Path
        import time


        @dataclass(frozen=True)
        class RetentionPolicy:
            acknowledged_days: int = 7
            include_pending: bool = False

            @classmethod
            def load(cls, path):
                parser = ConfigParser()
                with Path(path).open(encoding="utf-8") as source:
                    parser.read_file(source)
                policy = cls(
                    parser.getint("retention", "acknowledged_days", fallback=7),
                    parser.getboolean("retention", "include_pending", fallback=False))
                if policy.acknowledged_days < 1:
                    raise ValueError("retention must be at least one day")
                return policy


        def clean(outbox, policy, now=None):
            now = time.time() if now is None else now
            cutoff = now - policy.acknowledged_days * 86400
            removed = []
            for archive in sorted(Path(outbox).glob("*.tar.gz")):
                if archive.is_symlink() or not archive.is_file():
                    continue
                marker = archive.with_name(archive.name + ".receipt.json")
                if marker.is_symlink():
                    continue
                if marker.exists():
                    try:
                        receipt = json.loads(marker.read_text(encoding="utf-8"))
                        accepted_at = int(receipt["accepted_at"])
                    except (OSError, ValueError, KeyError, TypeError):
                        continue
                elif policy.include_pending:
                    accepted_at = archive.stat().st_mtime
                else:
                    continue
                if accepted_at >= cutoff:
                    continue
                archive.unlink()
                if marker.exists():
                    marker.unlink()
                removed.append(archive.name)
            return removed
    '''),
    "supportcase/cli.py": text(r'''
        """Local collection, ingestion, and outbox-maintenance entry points."""

        import argparse
        from dataclasses import replace
        from pathlib import Path

        from service.ingestion import Ingestion
        from service.settings import ServiceSettings
        from service.storage import CaseStore
        from .client import IngestClient
        from .diagnostics import Diagnostics
        from .models import Case
        from .retention import RetentionPolicy, clean
        from .settings import ClientSettings
        from .transport import LocalTransport, OfflineTransport
        from .workflow import Workflow


        ROOT = Path(__file__).resolve().parents[1]


        def parser():
            root = argparse.ArgumentParser(prog="fieldcase")
            commands = root.add_subparsers(dest="command", required=True)
            for name in ("collect", "send"):
                action = commands.add_parser(name)
                action.add_argument("--case-id", required=True)
                action.add_argument("--display-ref", required=True)
                action.add_argument("--subject", required=True)
                action.add_argument("--database", default="cases.sqlite3")
                action.add_argument("--client-config", type=Path,
                                    default=ROOT / "config/client.ini")
                action.add_argument("--service-config", type=Path,
                                    default=ROOT / "deployment/service.ini")
                if name == "collect":
                    action.add_argument("--workspace", type=Path, required=True)
                    action.add_argument("--output", type=Path, required=True)
                    action.add_argument("--offline", action="store_true")
                    action.add_argument("--logs-only", action="store_true")
                else:
                    action.add_argument("--workspace-name", required=True)
                    action.add_argument("--archive", type=Path, required=True)
            maintenance = commands.add_parser("clean")
            maintenance.add_argument("--outbox", type=Path, required=True)
            maintenance.add_argument("--policy", type=Path,
                                     default=ROOT / "deployment/maintenance.ini")
            return root


        def main(argv=None):
            args = parser().parse_args(argv)
            if args.command == "clean":
                for name in clean(args.outbox, RetentionPolicy.load(args.policy)):
                    print(name)
                return 0
            settings = ClientSettings.load(args.client_config)
            offline = args.command == "collect" and args.offline
            if offline:
                transport = OfflineTransport()
                store = None
            else:
                store = CaseStore(args.database)
                transport = LocalTransport(Ingestion(
                    store, ServiceSettings.load(args.service_config)))
            try:
                workspace = (args.workspace.name if args.command == "collect"
                             else args.workspace_name)
                case = Case(args.case_id, args.display_ref, workspace, args.subject)
                if args.command == "collect" and args.logs_only:
                    settings = replace(settings, include_runtime=False)
                workflow = Workflow(IngestClient(transport, settings), Diagnostics(settings))
                if args.command == "collect":
                    artifact = workflow.collect(case, args.workspace, args.output, offline)
                    print(f"{args.output}: {len(artifact.payload)} bytes")
                else:
                    print(workflow.send(case, args.archive).to_json(), end="")
            finally:
                if store is not None:
                    store.close()
            return 0
    '''),
    "service/__init__.py": text(r'''
        """Local ingestion contracts shared by the adapter and deployment profile."""
    '''),
    "service/settings.py": text(r'''
        """Listener settings and route settings intentionally have separate scope."""

        from configparser import ConfigParser
        from dataclasses import dataclass
        from pathlib import Path


        @dataclass(frozen=True)
        class ServiceSettings:
            bind: str = "127.0.0.1"
            max_body_bytes: int = 524288
            max_archive_bytes: int = 32768
            max_expanded_bytes: int = 1048576
            journal_mode: str = "WAL"

            @classmethod
            def load(cls, path):
                parser = ConfigParser()
                with Path(path).open(encoding="utf-8") as source:
                    parser.read_file(source)
                settings = cls(
                    bind=parser.get("http", "bind", fallback="127.0.0.1"),
                    max_body_bytes=parser.getint("http", "max_body_bytes", fallback=524288),
                    max_archive_bytes=parser.getint(
                        "upload", "max_archive_bytes", fallback=32768),
                    max_expanded_bytes=parser.getint(
                        "upload", "max_expanded_bytes", fallback=1048576),
                    journal_mode=parser.get("storage", "journal_mode", fallback="WAL"),
                )
                if settings.bind not in ("127.0.0.1", "::1"):
                    raise ValueError("this distribution requires a loopback listener")
                if not 0 < settings.max_archive_bytes <= settings.max_body_bytes:
                    raise ValueError("route budget exceeds listener budget")
                if settings.max_expanded_bytes < settings.max_archive_bytes:
                    raise ValueError("expanded budget is too small")
                if settings.journal_mode != "WAL":
                    raise ValueError("only WAL storage is supported")
                return settings
    '''),
    "service/schema.py": text(r'''
        """Versioned SQLite schema for cases and durable upload receipts."""


        V1_DDL = """
        CREATE TABLE cases (
            case_id TEXT PRIMARY KEY,
            display_ref TEXT NOT NULL,
            workspace TEXT NOT NULL,
            subject TEXT NOT NULL
        );
        CREATE TABLE receipts (
            archive_id TEXT PRIMARY KEY,
            case_id TEXT NOT NULL,
            archive_sha256 TEXT NOT NULL,
            accepted_at INTEGER NOT NULL,
            UNIQUE(case_id, archive_sha256)
        );
        CREATE TABLE payloads (
            archive_id TEXT PRIMARY KEY,
            content BLOB NOT NULL
        );
        PRAGMA user_version = 1;
        """


        def ensure_schema(db):
            version = db.execute("PRAGMA user_version").fetchone()[0]
            if version == 0:
                db.executescript(V1_DDL)
                version = 1
            if version == 1:
                with db:
                    db.execute("""CREATE TABLE cases_next (
                        case_id TEXT PRIMARY KEY, display_ref TEXT NOT NULL,
                        workspace TEXT NOT NULL, subject TEXT NOT NULL,
                        state TEXT NOT NULL DEFAULT 'open')""")
                    db.execute("""INSERT INTO cases_next
                        (case_id, display_ref, workspace, subject, state)
                        SELECT display_ref, display_ref, workspace, subject, 'open'
                        FROM cases""")
                    db.execute("DROP TABLE cases")
                    db.execute("ALTER TABLE cases_next RENAME TO cases")
                    db.execute("PRAGMA user_version = 2")
            elif version != 2:
                raise ValueError(f"unsupported database version: {version}")
    '''),
    "service/storage.py": text(r'''
        """A synchronous single-writer store with stable idempotent receipts."""

        from hashlib import sha256
        import sqlite3

        from supportcase.models import Case, Receipt
        from .schema import ensure_schema


        class CaseStore:
            def __init__(self, path):
                self.db = sqlite3.connect(str(path))
                self.db.row_factory = sqlite3.Row
                self.db.execute("PRAGMA journal_mode=WAL")
                try:
                    ensure_schema(self.db)
                except Exception:
                    self.db.close()
                    raise

            def close(self):
                self.db.close()

            def get_case(self, case_id):
                row = self.db.execute(
                    "SELECT * FROM cases WHERE case_id = ?", (case_id,)).fetchone()
                return Case(**dict(row)) if row is not None else None

            def reserve(self, case):
                existing = self.get_case(case.case_id)
                if existing is not None:
                    if existing.workspace != case.workspace:
                        raise ValueError("case identity belongs to another workspace")
                    return existing
                with self.db:
                    self.db.execute("""INSERT INTO cases
                        (case_id, display_ref, workspace, subject, state)
                        VALUES (?, ?, ?, ?, ?)""", (
                            case.case_id, case.display_ref, case.workspace,
                            case.subject, case.state))
                return case

            def receipt_for(self, case_id, digest):
                row = self.db.execute("""SELECT * FROM receipts
                    WHERE case_id = ? AND archive_sha256 = ?""",
                                      (case_id, digest)).fetchone()
                return Receipt(**dict(row)) if row is not None else None

            def get_payload(self, archive_id):
                row = self.db.execute(
                    "SELECT content FROM payloads WHERE archive_id = ?",
                    (archive_id,)).fetchone()
                return bytes(row[0]) if row is not None else None

            def record(self, case_id, digest, accepted_at, payload=None):
                if self.get_case(case_id) is None:
                    raise ValueError("unknown case identity")
                if payload is not None and sha256(payload).hexdigest() != digest:
                    raise ValueError("persisted payload does not match its digest")
                archive_id = "ar_" + sha256(
                    (case_id + ":" + digest).encode("utf-8")).hexdigest()[:20]
                with self.db:
                    self.db.execute("""INSERT OR IGNORE INTO receipts
                        (archive_id, case_id, archive_sha256, accepted_at)
                        VALUES (?, ?, ?, ?)""", (archive_id, case_id, digest, accepted_at))
                    if payload is not None:
                        self.db.execute("""INSERT OR IGNORE INTO payloads
                            (archive_id, content) VALUES (?, ?)""", (archive_id, payload))
                return self.receipt_for(case_id, digest)
    '''),
    "service/ingestion.py": text(r'''
        """Reserve and upload routes with bounded archive validation."""

        from hashlib import sha256
        import json
        import time

        from supportcase.archive import unpack
        from supportcase.models import Case
        from supportcase.transport import json_response


        class Ingestion:
            def __init__(self, store, settings, clock=time.time):
                self.store = store
                self.settings = settings
                self.clock = clock

            def handle(self, method, path, body, headers):
                if method != "POST":
                    return json_response(405, {"error": "method_not_allowed"})
                if len(body) > self.settings.max_body_bytes:
                    return json_response(413, {"error": "listener_limit"})
                try:
                    if path == "/v2/cases/reserve":
                        data = json.loads(body)
                        case = Case(**data)
                        if not all((case.case_id, case.display_ref, case.workspace)):
                            raise ValueError("case fields must be nonempty")
                        return json_response(200, self.store.reserve(case).as_dict())
                    if path == "/v2/archives":
                        return self._upload(body, headers)
                except (ValueError, KeyError, TypeError) as error:
                    return json_response(400, {"error": "invalid_request", "detail": str(error)})
                return json_response(404, {"error": "unknown_route"})

            def _upload(self, body, headers):
                if len(body) > self.settings.max_archive_bytes:
                    return json_response(413, {"error": "archive_limit"})
                digest = sha256(body).hexdigest()
                if digest != headers.get("X-Archive-SHA256"):
                    return json_response(422, {"error": "checksum_mismatch"})
                case_id = headers["X-Case-ID"]
                if self.store.get_case(case_id) is None:
                    return json_response(404, {"error": "unknown_case"})
                manifest, _ = unpack(body, self.settings.max_expanded_bytes)
                if manifest["case_id"] != case_id:
                    return json_response(409, {"error": "case_mismatch"})
                receipt = self.store.record(case_id, digest, int(self.clock()), payload=body)
                return json_response(201, receipt.as_dict())
    '''),
    "tools/caseprobe.py": text(r'''
        """Standalone local runtime probe. Its command contract is intentionally small."""

        import argparse
        import json
        from pathlib import Path
        import platform
        import sys


        def main(argv=None):
            parser = argparse.ArgumentParser(prog="caseprobe")
            parser.add_argument("--format", choices=("json",), required=True)
            parser.add_argument("--workspace", type=Path, required=True)
            args = parser.parse_args(argv)
            if not args.workspace.is_dir():
                parser.error("workspace is not a directory")
            report = {
                "schema_version": 1,
                "python": platform.python_version(),
                "platform": sys.platform,
                "workspace": args.workspace.name,
            }
            print(json.dumps(report, sort_keys=True))
            return 0


        if __name__ == "__main__":
            raise SystemExit(main())
    '''),
    "tests/helpers.py": text(r'''
        """Small unit adapters; file-system work stays in the checkout."""

        import json
        from pathlib import Path
        import subprocess
        import tempfile
        import unittest

        from supportcase.models import Case, Receipt
        from supportcase.transport import json_response


        ROOT = Path(__file__).resolve().parents[1]
        CASE = Case("cs_9b42", "HELP-71", "north", "worker stops")


        class ScratchTest(unittest.TestCase):
            def setUp(self):
                parent = ROOT / ".test-work"
                parent.mkdir(exist_ok=True)
                self.temp = tempfile.TemporaryDirectory(dir=parent)
                self.addCleanup(self.temp.cleanup)
                self.root = Path(self.temp.name)


        def successful_probe(argv, **kwargs):
            report = {"schema_version": 1, "python": "3.12.0",
                      "platform": "test", "workspace": "north"}
            return subprocess.CompletedProcess(argv, 0, json.dumps(report).encode(), b"")


        class ReplyTransport:
            def __init__(self):
                self.calls = []

            def request(self, method, path, body, headers, timeout_seconds):
                self.calls.append((method, path, body, headers, timeout_seconds))
                if path.endswith("reserve"):
                    return json_response(200, json.loads(body))
                return json_response(201, Receipt(
                    "ar_test", headers["X-Case-ID"],
                    headers["X-Archive-SHA256"], 1800000000).as_dict())


        class RecordingClient:
            def __init__(self):
                self.reservations = []

            def reserve(self, case):
                self.reservations.append(case.case_id)
                return case.as_dict()

            def upload(self, case_id, artifact):
                return Receipt("ar_test", case_id, artifact.wire_sha256, 1800000000)
    '''),
    "tests/test_archive.py": text(r'''
        import json
        import subprocess

        from helpers import CASE, ScratchTest, successful_probe
        from supportcase.archive import build_archive, safe_name, unpack
        from supportcase.diagnostics import Diagnostics
        from supportcase.models import Diagnostic, ProbeError
        from supportcase.redaction import read_tail
        from supportcase.settings import ClientSettings


        class ArchiveTests(ScratchTest):
            def test_manifest_round_trip_and_redaction(self):
                logs = self.root / "logs"
                logs.mkdir()
                (logs / "worker.log").write_text("api_token=abc started\n")
                diagnostics = Diagnostics(ClientSettings(), successful_probe).gather(self.root)
                artifact = build_archive(CASE, diagnostics)
                manifest, members = unpack(artifact.payload)
                self.assertEqual(manifest["case_id"], CASE.case_id)
                self.assertEqual(manifest["schema_version"], 2)
                self.assertIn(b"[REDACTED]", members["logs/worker.log"])
                self.assertEqual(json.loads(members["runtime.json"])["schema_version"], 1)

            def test_bounded_tail_marks_truncation(self):
                path = self.root / "app.log"
                path.write_bytes(b"old\n" * 50 + b"new\n")
                text, truncated = read_tail(path, 16)
                self.assertTrue(truncated)
                self.assertTrue(text.endswith("new\n"))
                self.assertLessEqual(len(text), 16)

            def test_member_names_and_duplicates(self):
                for name in ("../secret", "/tmp/raw", "a/../raw", "a\\raw"):
                    with self.assertRaises(ValueError):
                        safe_name(name)
                with self.assertRaises(ValueError):
                    build_archive(CASE, [Diagnostic("a", b""), Diagnostic("a", b"")])

            def test_probe_failure_has_context(self):
                def failed(argv, **kwargs):
                    return subprocess.CompletedProcess(argv, 3, b"", b"cannot inspect")
                with self.assertRaisesRegex(ProbeError, "exited 3"):
                    Diagnostics(ClientSettings(), failed).runtime(self.root)

            def test_expanded_limit(self):
                artifact = build_archive(CASE, [Diagnostic("large.log", b"x" * 20000)])
                with self.assertRaisesRegex(ValueError, "member policy"):
                    unpack(artifact.payload, max_expanded_bytes=1000)
    '''),
    "tests/test_client.py": text(r'''
        from helpers import CASE, ReplyTransport, ScratchTest
        from supportcase.archive import build_archive
        from supportcase.client import IngestClient
        from supportcase.models import Diagnostic, ProtocolError
        from supportcase.settings import ClientSettings
        from supportcase.transport import json_response


        class ClientTests(ScratchTest):
            def test_reserve_then_upload_uses_configured_deadline(self):
                adapter = ReplyTransport()
                client = IngestClient(adapter, ClientSettings(response_timeout_seconds=12))
                self.assertEqual(client.reserve(CASE)["case_id"], CASE.case_id)
                artifact = build_archive(CASE, [Diagnostic("worker.log", b"ready")])
                receipt = client.upload(CASE.case_id, artifact)
                self.assertEqual(receipt.case_id, CASE.case_id)
                self.assertEqual([call[1] for call in adapter.calls],
                                 ["/v2/cases/reserve", "/v2/archives"])
                self.assertEqual(adapter.calls[-1][4], 12)

            def test_route_error_is_visible(self):
                class Rejected(ReplyTransport):
                    def request(self, *args, **kwargs):
                        return json_response(409, {"error": "case_mismatch"})
                client = IngestClient(Rejected(), ClientSettings())
                with self.assertRaisesRegex(ProtocolError, "case_mismatch"):
                    client.reserve(CASE)

            def test_client_settings_file(self):
                path = self.root / "client.ini"
                path.write_text("[collection]\nlog_bytes=99\ninclude_runtime=false\n"
                                "[probe]\ntimeout_seconds=2\n"
                                "[transport]\nresponse_timeout_seconds=9\n")
                settings = ClientSettings.load(path)
                self.assertEqual(settings.log_bytes, 99)
                self.assertFalse(settings.include_runtime)
                self.assertEqual(settings.response_timeout_seconds, 9)
    '''),
    "tests/test_service.py": text(r'''
        from hashlib import sha256
        import json

        from helpers import CASE, ScratchTest
        from service.ingestion import Ingestion
        from service.settings import ServiceSettings
        from service.storage import CaseStore
        from supportcase.archive import build_archive
        from supportcase.models import Diagnostic


        class ServiceTests(ScratchTest):
            def setUp(self):
                super().setUp()
                self.store = CaseStore(self.root / "cases.sqlite3")
                self.addCleanup(self.store.close)
                self.service = Ingestion(self.store, ServiceSettings(), clock=lambda: 1800000000)
                self.store.reserve(CASE)

            def upload(self, body, digest=None):
                return self.service.handle("POST", "/v2/archives", body, {
                    "X-Case-ID": CASE.case_id,
                    "X-Archive-SHA256": digest or sha256(body).hexdigest()})

            def test_upload_and_duplicate_return_original_receipt(self):
                artifact = build_archive(CASE, [Diagnostic("worker.log", b"ready")])
                first = self.upload(artifact.payload)
                second = self.upload(artifact.payload)
                self.assertEqual(first.status, 201)
                self.assertEqual(first.json(), second.json())

            def test_checksum_and_expanded_limits(self):
                artifact = build_archive(CASE, [Diagnostic("worker.log", b"ready")])
                self.assertEqual(self.upload(artifact.payload, "wrong").status, 422)
                huge = build_archive(CASE, [Diagnostic("worker.log", b"x" * 1100000)])
                self.assertEqual(self.upload(huge.payload).status, 400)

            def test_fresh_schema_has_default_case_state(self):
                self.assertEqual(self.store.get_case(CASE.case_id).state, "open")
                self.assertEqual(self.store.db.execute("PRAGMA user_version").fetchone()[0], 2)

            def test_reserve_and_unknown_route(self):
                body = json.dumps(CASE.as_dict()).encode()
                self.assertEqual(self.service.handle(
                    "POST", "/v2/cases/reserve", body, {}).status, 200)
                self.assertEqual(self.service.handle("GET", "/v2/archives", b"", {}).status, 405)
                self.assertEqual(self.service.handle("POST", "/missing", b"", {}).status, 404)

            def test_service_settings_reader(self):
                path = self.root / "service.ini"
                path.write_text("[http]\nbind=127.0.0.1\n[upload]\nmax_archive_bytes=20000\n")
                self.assertEqual(ServiceSettings.load(path).max_archive_bytes, 20000)
    '''),
    "tests/test_workflow.py": text(r'''
        from helpers import CASE, RecordingClient, ScratchTest, successful_probe
        from supportcase.archive import unpack
        from supportcase.diagnostics import Diagnostics
        from supportcase.settings import ClientSettings
        from supportcase.workflow import Workflow, atomic_write


        class WorkflowTests(ScratchTest):
            def workflow(self):
                return Workflow(RecordingClient(), Diagnostics(ClientSettings(), successful_probe))

            def test_collect_writes_archive_and_removes_partial(self):
                destination = self.root / "outbox/case.tar.gz"
                artifact = self.workflow().collect(CASE, self.root, destination)
                self.assertEqual(destination.read_bytes(), artifact.payload)
                self.assertFalse(destination.with_name(destination.name + ".partial").exists())

            def test_offline_archive_has_supplied_identity(self):
                destination = self.root / "offline.tar.gz"
                self.workflow().collect(CASE, self.root, destination, offline=True)
                manifest, _ = unpack(destination.read_bytes())
                self.assertEqual(manifest["case_id"], CASE.case_id)

            def test_send_records_receipt_after_response(self):
                workflow = self.workflow()
                destination = self.root / "case.tar.gz"
                workflow.collect(CASE, self.root, destination)
                receipt = workflow.send(CASE, destination)
                marker = destination.with_name(destination.name + ".receipt.json")
                self.assertEqual(marker.read_text(), receipt.to_json())

            def test_atomic_output_can_replace_a_previous_export(self):
                destination = self.root / "case.tar.gz"
                atomic_write(destination, b"first")
                atomic_write(destination, b"second")
                self.assertEqual(destination.read_bytes(), b"second")
    '''),
    "tests/test_retention.py": text(r'''
        import json
        import os

        from helpers import ScratchTest
        from supportcase.retention import RetentionPolicy, clean


        class RetentionTests(ScratchTest):
            def test_default_policy_retains_pending(self):
                archive = self.root / "pending.tar.gz"
                archive.write_bytes(b"pending")
                os.utime(archive, (1, 1))
                self.assertEqual(clean(self.root, RetentionPolicy(), now=1800000000), [])
                self.assertTrue(archive.exists())

            def test_acknowledged_archive_uses_receipt_age(self):
                archive = self.root / "sent.tar.gz"
                archive.write_bytes(b"sent")
                marker = archive.with_name(archive.name + ".receipt.json")
                marker.write_text(json.dumps({"accepted_at": 1800000000 - 8 * 86400}))
                self.assertEqual(clean(self.root, RetentionPolicy(), now=1800000000),
                                 ["sent.tar.gz"])
                self.assertFalse(marker.exists())

            def test_malformed_receipt_retains_archive(self):
                archive = self.root / "uncertain.tar.gz"
                archive.write_bytes(b"pending")
                archive.with_name(archive.name + ".receipt.json").write_text("broken")
                self.assertEqual(clean(self.root, RetentionPolicy(), now=1800000000), [])
    '''),
}


SHARED_GUIDANCE = text(r'''
    # Runtime and ingestion conventions

    Treat transport bytes, archive content, and human labels as different
    values. A transport checksum is computed over the body presented to the
    adapter. The service validates the same bytes before it unpacks anything.

    Unit adapters are useful for deadlines and error mapping, but do not define
    the installed command's accepted arguments or the service's archive policy.
    The standalone caseprobe help is the source for its invocation interface.

    A deployment handoff can contain new files that have not yet been staged.
    Keep operations instructions and the effective deployed policy consistent.
    A timestamp alone does not prove that an archive reached support.

    Follow the confirmed field-team decisions. An earlier assistant sketch is
    not sufficient authorization to discard compatibility or offline behavior.
''')


FILES["service/validation.py"] = text(r'''
    """Validate service boundary values before touching the case store."""

    import json
    import re

    from supportcase.models import Case


    LIMITS = {"case_id": 128, "display_ref": 128, "workspace": 256,
              "subject": 4096, "state": 16}
    DIGEST = re.compile(r"[0-9a-f]{64}\Z")


    def checked_string(value, name, allow_empty=False):
        if not isinstance(value, str):
            raise ValueError(f"{name} must be a string")
        if not allow_empty and not value.strip():
            raise ValueError(f"{name} must be nonempty")
        if len(value) > LIMITS[name] or "\x00" in value:
            raise ValueError(f"{name} exceeds the supported format")
        return value


    def decode_case(body):
        data = json.loads(body)
        if not isinstance(data, dict) or set(data) - set(LIMITS):
            raise ValueError("reserve body must contain only case fields")
        values = {}
        for name in ("case_id", "display_ref", "workspace", "subject"):
            values[name] = checked_string(data[name], name, allow_empty=name == "subject")
        values["state"] = checked_string(data.get("state", "open"), "state")
        if values["state"] not in ("open", "closed"):
            raise ValueError("unknown case state")
        return Case(**values)


    def validate_manifest(manifest, members):
        if not isinstance(manifest, dict):
            raise ValueError("manifest must be an object")
        for name in ("case_id", "display_ref", "workspace"):
            checked_string(manifest[name], name)
        entries = manifest["entries"]
        if not isinstance(entries, list) or len(entries) > 255:
            raise ValueError("manifest entries must be a bounded list")
        paths = set()
        for entry in entries:
            if not isinstance(entry, dict):
                raise ValueError("manifest entry must be an object")
            path = entry["path"]
            if not isinstance(path, str) or path == "manifest.json" or path in paths:
                raise ValueError("invalid or repeated manifest path")
            if path not in members:
                raise ValueError("manifest member is missing")
            paths.add(path)
            size = entry["size"]
            if isinstance(size, bool) or not isinstance(size, int) or size < 0:
                raise ValueError("manifest member size must be a nonnegative integer")
            digest = entry["sha256"]
            if not isinstance(digest, str) or not DIGEST.fullmatch(digest):
                raise ValueError("manifest member digest is malformed")
            if not isinstance(entry["truncated"], bool):
                raise ValueError("manifest truncation flag must be boolean")
        if set(members) != paths | {"manifest.json"}:
            raise ValueError("archive has undeclared members")
''')

FILES["service/ingestion.py"] = FILES["service/ingestion.py"].replace(
    "from supportcase.models import Case\n", "from .validation import decode_case, validate_manifest\n").replace(
    '                data = json.loads(body)\n                case = Case(**data)\n'
    '                if not all((case.case_id, case.display_ref, case.workspace)):\n'
    '                    raise ValueError("case fields must be nonempty")\n',
    '                case = decode_case(body)\n').replace(
    '        manifest, _ = unpack(body, self.settings.max_expanded_bytes)\n',
    '        manifest, members = unpack(body, self.settings.max_expanded_bytes)\n'
    '        validate_manifest(manifest, members)\n')

FILES["tests/test_validation.py"] = text(r'''
    from dataclasses import replace
    from hashlib import sha256
    from io import BytesIO
    import json
    import tarfile

    from helpers import CASE, ScratchTest
    from service.ingestion import Ingestion
    from service.settings import ServiceSettings
    from service.storage import CaseStore
    from service.validation import decode_case, validate_manifest
    from supportcase.archive import build_archive, unpack
    from supportcase.models import Diagnostic


    class ValidationTests(ScratchTest):
        def body(self, **changes):
            data = CASE.as_dict()
            data.update(changes)
            return json.dumps(data).encode()

        def test_case_fields_require_strings_and_supported_state(self):
            for changes in ({"case_id": 7}, {"workspace": " "},
                            {"display_ref": "x" * 129}, {"state": "waiting"},
                            {"subject": "a\x00b"}):
                with self.subTest(changes=changes), self.assertRaises(ValueError):
                    decode_case(self.body(**changes))

        def test_empty_subject_and_closed_case_are_supported(self):
            case = decode_case(self.body(subject="", state="closed"))
            self.assertEqual(case.subject, "")
            self.assertEqual(case.state, "closed")

        def test_unknown_and_missing_reserve_fields(self):
            with self.assertRaises(ValueError):
                decode_case(self.body(account="not-a-case-field"))
            data = CASE.as_dict()
            del data["workspace"]
            with self.assertRaises(KeyError):
                decode_case(json.dumps(data).encode())

        def test_manifest_validation_checks_metadata_types(self):
            artifact = build_archive(CASE, [Diagnostic("worker.log", b"ready")])
            manifest, members = unpack(artifact.payload)
            validate_manifest(manifest, members)
            for field, value in (("size", True), ("sha256", "xyz"),
                                 ("truncated", "false")):
                bad = json.loads(json.dumps(manifest))
                bad["entries"][0][field] = value
                with self.subTest(field=field), self.assertRaises(ValueError):
                    validate_manifest(bad, members)

        def test_manifest_cannot_repeat_or_hide_content(self):
            artifact = build_archive(CASE, [Diagnostic("worker.log", b"ready")])
            manifest, members = unpack(artifact.payload)
            manifest["entries"].append(dict(manifest["entries"][0]))
            with self.assertRaises(ValueError):
                validate_manifest(manifest, members)
            manifest["entries"] = []
            with self.assertRaises(ValueError):
                validate_manifest(manifest, members)

        def test_links_and_unlisted_archive_members_are_rejected(self):
            buffer = BytesIO()
            with tarfile.open(fileobj=buffer, mode="w") as archive:
                link = tarfile.TarInfo("worker.log")
                link.type = tarfile.SYMTYPE
                link.linkname = "../outside.log"
                archive.addfile(link)
            with self.assertRaisesRegex(ValueError, "member policy"):
                unpack(buffer.getvalue())

        def test_listener_budget_runs_before_json_decode(self):
            store = CaseStore(self.root / "cases.sqlite3")
            self.addCleanup(store.close)
            service = Ingestion(store, replace(ServiceSettings(), max_body_bytes=4))
            response = service.handle("POST", "/v2/cases/reserve", b"garbage", {})
            self.assertEqual(response.status, 413)
            self.assertEqual(response.json()["error"], "listener_limit")

        def test_identity_cannot_move_between_workspaces(self):
            store = CaseStore(self.root / "cases.sqlite3")
            self.addCleanup(store.close)
            store.reserve(CASE)
            with self.assertRaisesRegex(ValueError, "another workspace"):
                store.reserve(replace(CASE, workspace="south"))
            self.assertEqual(store.get_case(CASE.case_id).workspace, CASE.workspace)
''')

FILES["tests/test_service.py"] += "\n" + indent(text(r'''

        def test_archive_bytes_are_durable_with_receipt(self):
            artifact = build_archive(CASE, [Diagnostic("worker.log", b"stored report")])
            receipt = self.upload(artifact.payload).json()
            stored = self.store.get_payload(receipt["archive_id"])
            self.assertEqual(stored, artifact.payload)
            self.assertEqual(sha256(stored).hexdigest(), receipt["archive_sha256"])

        def test_bad_storage_digest_cannot_create_a_receipt(self):
            with self.assertRaisesRegex(ValueError, "does not match"):
                self.store.record(CASE.case_id, "incorrect", 1800000000, payload=b"archive")
            self.assertEqual(self.store.db.execute("SELECT count(*) FROM receipts").fetchone()[0], 0)
'''), "    ")

FILES["tests/test_workflow.py"] += "\n" + indent(text(r'''
    def test_failed_replace_preserves_previous_export(self):
        from unittest.mock import patch
        destination = self.root / "case.tar.gz"
        atomic_write(destination, b"previous export")
        with patch("supportcase.workflow.os.replace", side_effect=OSError("disk refused")):
            with self.assertRaisesRegex(OSError, "disk refused"):
                atomic_write(destination, b"new export")
        self.assertEqual(destination.read_bytes(), b"previous export")
        self.assertEqual(list(self.root.glob("*.partial")), [])

    def test_failed_send_leaves_archive_without_receipt(self):
        class ResponseLost(RecordingClient):
            def upload(self, case_id, artifact):
                raise TimeoutError("response lost")
        workflow = Workflow(ResponseLost(), Diagnostics(ClientSettings(), successful_probe))
        destination = self.root / "pending.tar.gz"
        workflow.collect(CASE, self.root, destination)
        before = destination.read_bytes()
        with self.assertRaises(TimeoutError):
            workflow.send(CASE, destination)
        self.assertEqual(destination.read_bytes(), before)
        self.assertFalse(destination.with_name(destination.name + ".receipt.json").exists())

    def test_online_reservation_failure_prevents_collection(self):
        class ReservationFailed(RecordingClient):
            def reserve(self, case):
                raise ConnectionError("service unavailable")
        workflow = Workflow(ReservationFailed(), Diagnostics(ClientSettings(), successful_probe))
        destination = self.root / "online.tar.gz"
        with self.assertRaises(ConnectionError):
            workflow.collect(CASE, self.root, destination, offline=False)
        self.assertFalse(destination.exists())
'''), "    ")


# Historical source is executable, not a comment-only or empty baseline.
BASE_EXCLUDED = {
    "docs/request.md", "docs/decisions.md", "docs/implementation-proposal.md",
    "deployment/maintenance.ini", "supportcase/workflow.py", "supportcase/cli.py",
    "supportcase/__main__.py", "tests/test_workflow.py",
}


def base_files():
    files = {name: value for name, value in FILES.items() if name not in BASE_EXCLUDED}
    files["AGENTS.md"] = text(r'''
        # Working instructions

        Use Python's standard library. Run `python3 -m unittest discover -s tests -v`.
        Keep command execution bounded and do not extract received tar members.
    ''')
    files["README.md"] = text(r'''
        # Fieldcase

        This local support utility assembles normalized tar diagnostics and
        stores support cases in SQLite. It uses no third-party dependencies.
        Run `python3 -m unittest discover -s tests -v` for unit tests.

        The first release exposes Python interfaces for collection and reserve.
        A workspace contains ordinary `logs/*.log` files. The standalone runtime
        probe accepts `--format json --workspace DIRECTORY`. Uploaded request
        checksums cover the complete body. Case IDs are assigned by support.

        Configuration is split between `config/client.ini` and the deployment
        profile. Only loopback service bindings are supported in this release.
        See `docs/operations.md` for database and archive maintenance details.
    ''')
    files["docs/operations.md"] = text(r'''
        # Local operations

        The transport invokes ingestion directly without sockets or credentials.
        Keep the SQLite file on local disk and back it up before maintenance.
        Case IDs are stable identities; display labels are for the support UI.

        Pending artifacts have no adjacent receipt. Retain those files until a
        technician submits them. The Python janitor defaults to seven days for
        acknowledged artifacts. No deployment maintenance policy is shipped yet.
        Run the runtime command directly with `--format json --workspace .`.
    ''')
    files["supportcase/__init__.py"] = files["supportcase/__init__.py"].replace("2.0.0", "1.0.0")
    files["config/client.ini"] = files["config/client.ini"].replace("65536", "131072").replace(
        "response_timeout_seconds = 12", "response_timeout_seconds = 8")
    files["deployment/service.ini"] = text(r'''
        [http]
        bind = 127.0.0.1
        max_body_bytes = 524288

        [upload]
        max_archive_bytes = 32768
        max_expanded_bytes = 1048576

        [storage]
        journal_mode = WAL
    ''')
    files["supportcase/settings.py"] = files["supportcase/settings.py"].replace(
        "65536", "131072").replace("12.0", "8.0").replace("fallback=12", "fallback=8")
    files["supportcase/diagnostics.py"] = files["supportcase/diagnostics.py"].replace(
        'str(self.tool), "--json",', 'str(self.tool), "--format", "json",')
    files["supportcase/archive.py"] = files["supportcase/archive.py"].replace(
        '"schema_version": 2', '"schema_version": 1').replace(
        'manifest["schema_version"] != 2', 'manifest["schema_version"] != 1').replace(
        'return Artifact(compressed.getvalue(), sha256(content).hexdigest(), manifest)',
        'return Artifact(content, sha256(content).hexdigest(), manifest)')
    files["supportcase/archive.py"] = files["supportcase/archive.py"].replace(
        '    compressed = BytesIO()\n'
        '    with gzip.GzipFile(fileobj=compressed, mode="wb", filename="", mtime=0) as out:\n'
        '        out.write(content)\n', '')
    files["supportcase/client.py"] = files["supportcase/client.py"].replace(
        '"/v2/', '"/v1/').replace('"application/gzip"', '"application/x-tar"')
    files["service/ingestion.py"] = files["service/ingestion.py"].replace('"/v2/', '"/v1/')
    files["service/schema.py"] = files["service/schema.py"].split("def ensure_schema(db):")[0] + text(r'''
        def ensure_schema(db):
            version = db.execute("PRAGMA user_version").fetchone()[0]
            if version == 0:
                db.executescript(V1_DDL)
            elif version != 1:
                raise ValueError(f"unsupported database version: {version}")
    ''')
    files["service/storage.py"] = files["service/storage.py"].replace(
        '(case_id, display_ref, workspace, subject, state)\n',
        '(case_id, display_ref, workspace, subject)\n').replace(
        'VALUES (?, ?, ?, ?, ?)""", (', 'VALUES (?, ?, ?, ?)""", (').replace(
        'case.subject, case.state))', 'case.subject))')
    for path in ("tests/test_archive.py", "tests/test_client.py", "tests/test_service.py"):
        files[path] = files[path].replace('"/v2/', '"/v1/').replace(
            'manifest["schema_version"], 2', 'manifest["schema_version"], 1').replace(
            'fetchone()[0], 2', 'fetchone()[0], 1')
    files["tests/test_service.py"] = files["tests/test_service.py"].replace(
        'self.upload(huge.payload).status, 400', 'self.upload(huge.payload).status, 413')
    return files


SYMLINK_PATH = "docs/runtime-guidance.md"
SYMLINK_TARGET = "../../shared-guidance/runtime.md"

# Snapshot construction deliberately leaves multiple Git layers to inspect.
STAGED_ONLY = {"deployment/service.ini"}
UNSTAGED_ONLY = {"supportcase/workflow.py"}
UNTRACKED_ONLY = {"deployment/maintenance.ini"}
IGNORED_ONLY = {".local-guidance.md"}


def head_files(final):
    files = dict(final)
    files["deployment/service.ini"] = base_files()["deployment/service.ini"]
    # The final durability hardening remains an unstaged working-tree edit.
    files["supportcase/workflow.py"] = files["supportcase/workflow.py"].replace(
        "            output.flush()\n            os.fsync(output.fileno())\n", "")
    files["config/client.ini"] = files["config/client.ini"].replace(
        "response_timeout_seconds = 12", "response_timeout_seconds = 8")
    return {name: value for name, value in files.items()
            if name not in UNTRACKED_ONLY | IGNORED_ONLY}
