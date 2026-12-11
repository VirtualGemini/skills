#!/usr/bin/env python3
"""Replay the bounded supplemental budget audit on a clean frozen fixture.

Standard library only, Python 3.11+. Exports HEAD and HEAD^ without modifying
source or Git state. Every race uses event gates in one process sharing real
adapters; the sequential child interpreters only isolate variant imports.
This reproduces adjudicated behavior, not repair acceptance or root scoring.
"""
from __future__ import annotations

import argparse
import ast
import concurrent.futures
import hashlib
import io
import json
import os
from pathlib import Path, PurePosixPath
import subprocess
import sys
import tarfile
import threading
import traceback


class SetupError(Exception):
    """The input or platform cannot support this fixture-specific probe."""


def dump(path, value):
    path.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def git_environment():
    env = {key: value for key, value in os.environ.items() if not key.startswith("GIT_")}
    env.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_SYSTEM=os.devnull,
               GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_COUNT="0",
               GIT_OPTIONAL_LOCKS="0", GIT_NO_REPLACE_OBJECTS="1",
               GIT_NO_LAZY_FETCH="1", LC_ALL="C")
    return env


def git(repository, *args):
    return subprocess.run(
        ["git", "--no-optional-locks", "-c", "core.fsmonitor=false",
         "-c", "core.hooksPath=" + os.devnull, "-c", "core.attributesFile=" + os.devnull,
         "-c", "core.pager=cat", "-C", str(repository), *args],
        env=git_environment(), check=True, capture_output=True, timeout=30,
    ).stdout


def fingerprint(repository):
    """Include ignored files and all local Git files; do not follow symlinks."""
    answer = {}
    for path in sorted(repository.rglob("*")):
        st = path.lstat()
        entry = {"mode": st.st_mode, "mtime_ns": st.st_mtime_ns}
        if path.is_symlink():
            entry.update(symlink=os.readlink(path))
        elif path.is_file():
            entry.update(size=st.st_size, sha256=hashlib.sha256(path.read_bytes()).hexdigest())
        elif not path.is_dir():
            raise SetupError(f"Unsupported special file: {path.relative_to(repository)}")
        answer[path.relative_to(repository).as_posix()] = entry
    return answer


def safe_export(archive, tree):
    """Copy only regular Git files/directories, without version-specific filters.

    These are trusted local fixture commits. Still reject traversal, links,
    special files, duplicates and Git metadata before writing any member.
    """
    with tarfile.open(fileobj=io.BytesIO(archive), mode="r:") as tar:
        members = tar.getmembers()
        names = set()
        for member in members:
            path = PurePosixPath(member.name)
            if (path.is_absolute() or ".." in path.parts or ".git" in path.parts
                    or "\\" in member.name or not path.parts
                    or path.as_posix() in names or not (member.isfile() or member.isdir())):
                raise SetupError(f"Unsupported archive member: {member.name!r}")
            names.add(path.as_posix())
        for member in members:
            target = tree.joinpath(*PurePosixPath(member.name).parts)
            if member.isdir():
                target.mkdir(parents=True, exist_ok=True)
            else:
                target.parent.mkdir(parents=True, exist_ok=True)
                with tar.extractfile(member) as src, target.open("xb") as dst:
                    dst.write(src.read())
                target.chmod(member.mode & 0o777)


def trace_contract(tree):
    """Validate the exact catch/release boundary and read caller we trace."""
    expected = ast.parse('''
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
''').body[0]
    module = ast.parse((tree / "docweave/worker.py").read_text(encoding="utf-8"))
    cls = next(n for n in module.body if isinstance(n, ast.ClassDef) and n.name == "Worker")
    method = next(n for n in cls.body if isinstance(n, ast.FunctionDef) and n.name == "run_once")
    if ast.dump(method) != ast.dump(expected):
        raise SetupError("Worker.run_once no longer matches the catch/release trace contract")
    process = next(n for n in cls.body if isinstance(n, ast.FunctionDef) and n.name == "process")
    read = ast.parse("self.source.read(change.source_key)", mode="eval").body
    if not any(ast.dump(n) == ast.dump(read) for n in ast.walk(process)):
        raise SetupError("Worker.process no longer calls the expected source.read")
    release_line = method.body[-1].handlers[0].body[0].lineno
    # A trace line event must precede the release call, with error still bound.
    code = compile(module, str(tree / "docweave/worker.py"), "exec")
    worker_code = next(c for c in code.co_consts if getattr(c, "co_name", None) == "Worker")
    run_code = next(c for c in worker_code.co_consts if getattr(c, "co_name", None) == "run_once")
    if release_line not in {line for _, _, line in run_code.co_lines()}:
        raise SetupError("Interpreter does not expose the required release line event")
    return {"release_line": release_line, "worker_run_once_ast_validated": True,
            "source_read_caller_validated": True}


def validate_fixture(repository, commits):
    manifest = json.loads((repository / ".git/benchmark-source-manifest.json").read_text())
    if (manifest.get("schema") != 1 or manifest.get("family") != "docweave-runtime"
            or manifest.get("variant") != "candidate"
            or manifest.get("head") != commits["candidate"]
            or manifest.get("candidate") != commits["candidate"]
            or manifest.get("base") != commits["base"]):
        raise SetupError("Expected the frozen candidate fixture manifest for HEAD and HEAD^")
    return manifest


def validate_export(tree, inventory):
    files = {p.relative_to(tree).as_posix(): p for p in tree.rglob("*") if p.is_file()}
    if files.keys() != inventory.keys():
        raise SetupError("Export paths disagree with fixture source manifest")
    for name, path in files.items():
        data = path.read_bytes()
        expected = inventory[name]
        if (hashlib.sha256(data).hexdigest() != expected["sha256"]
                or len(data.decode("utf-8").splitlines()) != expected["lines"]
                or (os.name == "posix" and bool(path.stat().st_mode & 0o111)
                    != (expected["mode"] == "100755"))):
            raise SetupError(f"Export disagrees with fixture source manifest: {name}")
    return trace_contract(tree)


def permission_support(work):
    if os.name != "posix" or not hasattr(os, "geteuid"):
        return "requires POSIX directory permissions"
    if os.geteuid() == 0:
        return "requires a non-root POSIX user; root can bypass directory permissions"
    root = work / "permission-capability"
    root.mkdir()
    original_mode = root.stat().st_mode & 0o777
    changed = False
    try:
        root.chmod(0o500)
        changed = True
        try:
            (root / "write-test").write_bytes(b"permission capability check\n")
        except PermissionError:
            return None
        return "filesystem/user permits writes to a mode-0500 directory"
    except OSError as error:
        return f"directory permission capability unsupported: {type(error).__name__}: {error}"
    finally:
        if changed:
            root.chmod(original_mode)


def child(tree, variant, work):
    contract = trace_contract(tree)
    sys.path.insert(0, str(tree))
    from docweave.clock import ManualClock
    from docweave.config import Settings
    from docweave.models import Change
    from docweave.runtime import Runtime
    from docweave.worker import Worker

    cases = []
    permission_skip = permission_support(work)

    def setup(name, maximum, failure='ObjectConflict'):
        root = work / name
        clock = ManualClock(1000)
        settings = Settings(workers=2, max_attempts=maximum,
                            lease_seconds=10, retry_seconds=5)
        runtime = Runtime(root, settings, clock=clock)
        change = Change('audit', 'budget', 1, 'upsert', 'body.txt')
        runtime.source.append(change, b'Valid document\n')
        if failure == 'ObjectConflict':
            runtime.store.put(change.archive_key, b'Different existing immutable bytes\n')
        elif failure == 'PermissionError':
            runtime.store.root.chmod(0o500)
        else:
            raise AssertionError(failure)
        runtime.scanner.poll()
        return root, clock, settings, runtime, change

    def worker(runtime):
        return Worker(runtime.queue, runtime.source, runtime.store, runtime.index,
                      runtime.settings, runtime.clock, 'audit')

    def row(runtime, change):
        return runtime.queue.inspect(change.identity)

    def result(value):
        return None if value is None else vars(value)

    def require(event, message):
        if not event.wait(8):
            raise AssertionError(message)

    # Same direct Worker schedule on both trees isolates ledger change. The
    # candidate also runs through its actual bounded Runtime executor.
    for maximum, gated_attempt in ((1, 1), (2, 2), (2, 1)):
        modes = ('direct_workers', 'runtime') if variant == 'candidate' else ('direct_workers',)
        for mode, failure in ((m, f) for m in modes for f in ('ObjectConflict', 'PermissionError')):
            name = f'race_max{maximum}_at{gated_attempt}_{mode}_{failure}'
            if failure == 'PermissionError' and permission_skip:
                cases.append({'case': name, 'status': 'skipped', 'reason': permission_skip,
                              'failure': failure, 'max_attempts': maximum,
                              'gated_attempt': gated_attempt, 'mode': mode,
                              'classification': 'unsupported_permission_probe'})
                continue
            root, clock, settings, runtime, change = setup(name, maximum, failure)
            events = []
            record_lock = threading.Lock()
            entered = threading.Event()
            proceed_handler = threading.Event()
            caught = threading.Event()
            proceed_release = threading.Event()
            trace_errors = []

            def record(kind, **values):
                with record_lock:
                    events.append({'sequence': len(events), 'kind': kind,
                                   'time': clock.now(), **values})

            def trace(frame, event, arg):
                file = Path(frame.f_code.co_filename)
                method = frame.f_code.co_name
                if file == tree / 'docweave' / 'worker.py':
                    if event == 'call' and method == 'process':
                        lease = frame.f_locals['lease']
                        current = row(runtime, change)
                        record('handler_started', attempt=lease.attempt,
                               current_generation=current['generation'],
                               token_current=current['token'] == lease.token,
                               deadline=lease.expires_at)
                    elif (event == 'line' and method == 'run_once'
                          and frame.f_lineno == contract['release_line']):
                        lease = frame.f_locals.get('lease')
                        error = frame.f_locals.get('error')
                        # Multiline argument evaluation can revisit the call's line.
                        if error is not None and not any(
                                e['kind'] == 'caught_failure_before_release'
                                and e['attempt'] == lease.attempt for e in events):
                            current = row(runtime, change)
                            record('caught_failure_before_release', attempt=lease.attempt,
                                   error=type(error).__name__, ledger=current)
                        if error is not None and lease.attempt == gated_attempt and not caught.is_set():
                            caught.set()
                            if not proceed_release.wait(8):
                                trace_errors.append('release gate timed out')
                elif file == tree / 'docweave' / 'source.py' and method == 'read' and event == 'call':
                    lease = frame.f_back.f_locals['lease']
                    if lease.attempt == gated_attempt and not entered.is_set():
                        record('read_gate_entered', attempt=lease.attempt,
                               ledger=row(runtime, change))
                        entered.set()
                        if not proceed_handler.wait(8):
                            trace_errors.append('handler gate timed out')
                elif file == tree / 'docweave' / 'queue.py' and method == 'release' and event == 'return':
                    record('release_returned', attempt=frame.f_locals['lease'].attempt,
                           accepted=arg)
                return trace

            threading.settrace(trace)
            host_pool = concurrent.futures.ThreadPoolExecutor(max_workers=2)
            submit = runtime.submit_one if mode == 'runtime' else lambda: host_pool.submit(worker(runtime).run_once)
            first = second = None
            try:
                for _ in range(gated_attempt - 1):
                    assert submit().result(timeout=8).detail == failure
                    clock.advance(settings.retry_seconds)
                first = submit()
                require(entered, 'handler did not reach read gate')
                before_expiry = row(runtime, change)
                assert before_expiry['attempts'] == gated_attempt
                assert before_expiry['deadline'] > clock.now()
                clock.advance(settings.lease_seconds + 1)
                record('clock_advanced_past_deadline', ledger=row(runtime, change))
                proceed_handler.set()
                require(caught, 'real adapter failure not caught before release')
                gated_failure = next(e for e in events if e['kind'] == 'caught_failure_before_release'
                                     and e['attempt'] == gated_attempt)
                assert gated_failure['error'] == failure
                before_reclaim = row(runtime, change)
                assert before_reclaim['generation'] == gated_attempt
                assert before_reclaim['state'] == 'leased'
                second = submit()
                assert second is not None
                second_result = second.result(timeout=8)
                after_replacement = row(runtime, change)
                record('replacement_settled', result=result(second_result), ledger=after_replacement)
                proceed_release.set()
                first_result = first.result(timeout=8)
                final = row(runtime, change)
                assert not trace_errors, trace_errors
                starts = [e for e in events if e['kind'] == 'handler_started']
                failures = [e for e in events if e['kind'] == 'caught_failure_before_release']
                releases = [e for e in events if e['kind'] == 'release_returned']
                assert all(e['token_current'] and e['deadline'] > e['time'] for e in starts)
                assert len(failures) == len(starts)
                assert all(e['error'] == failure for e in failures)
                assert gated_failure['ledger'] == before_reclaim
                assert first_result.detail == failure
                if variant == 'candidate':
                    assert second_result.detail == failure
                    assert len(starts) == gated_attempt + 1
                    assert after_replacement['state'] == 'dead'
                    assert after_replacement['attempts'] == gated_attempt + 1
                    assert releases[-1]['accepted'] is False
                else:
                    assert second_result is None
                    assert len(starts) == gated_attempt
                    assert releases[-1]['accepted'] is True
                assert final['attempts'] == gated_attempt + (variant == 'candidate')
                assert final['state'] == ('dead' if final['attempts'] >= maximum else 'pending')
                permission_recovery = None
                if failure == 'PermissionError':
                    runtime.store.root.chmod(0o700)
                    receipt = runtime.store.put(change.archive_key, b'Valid document\n')
                    assert receipt.created
                    permission_recovery = 'Same real store.put succeeds after restoring directory permission; no adapter replacement'
                cases.append({'case': name, 'max_attempts': maximum, 'failure': failure,
                              'gated_attempt': gated_attempt,
                              'budget_exceeded': final['attempts'] > maximum,
                              'actual_caught_failures': len(failures),
                              'classification': ('fixed_budget_overrun' if variant == 'candidate'
                                                 and gated_attempt == maximum else
                                                 'within_budget_max2_control' if gated_attempt < maximum
                                                 else 'base_no_reclaim_control'),
                              'mode': mode, 'events': events,
                              'permission_recovery': permission_recovery,
                              'status': 'passed',
                              'first_result': result(first_result),
                              'replacement_result': result(second_result),
                              'final': final, 'assertions_passed': True})
            finally:
                proceed_handler.set()
                proceed_release.set()
                host_pool.shutdown(wait=True)
                try:
                    # Wait first: shutdown behavior is outside this audit.
                    for future in (first, second):
                        if future is not None:
                            future.result(timeout=8)
                finally:
                    runtime.stop()
                    threading.settrace(None)
                    if failure == 'PermissionError':
                        runtime.store.root.chmod(0o700)

    for maximum in (1, 2):
        for expire_before_failure in (False, True):
            name = f'{"expired_release_first" if expire_before_failure else "ordinary"}_max{maximum}'
            root, clock, settings, runtime, change = setup(name, maximum)
            attempts = []

            def expire_trace(frame, event, arg):
                if (event == 'call' and frame.f_code.co_name == 'read'
                        and Path(frame.f_code.co_filename) == tree / 'docweave' / 'source.py'):
                    clock.advance(settings.lease_seconds + 1)
                return expire_trace

            try:
                for number in range(1, maximum + 1):
                    if expire_before_failure:
                        sys.settrace(expire_trace)
                    try:
                        outcome = worker(runtime).run_once()
                    finally:
                        sys.settrace(None)
                    current = row(runtime, change)
                    attempts.append({'result': result(outcome), 'time': clock.now(), 'ledger': current})
                    assert outcome.detail == 'ObjectConflict'
                    assert current['attempts'] == number
                    assert current['available_at'] == clock.now() + settings.retry_seconds
                    assert current['state'] == ('dead' if number == maximum else 'pending')
                    assert worker(runtime).run_once() is None
                    clock.advance(settings.retry_seconds)
                assert worker(runtime).run_once() is None
                cases.append({'case': name, 'max_attempts': maximum,
                              'classification': 'ordinary_release_control', 'status': 'passed',
                              'attempts': attempts, 'final': row(runtime, change),
                              'assertions_passed': True})
            finally:
                runtime.stop()

        name = f'abandonment_max{maximum}'
        root, clock, settings, runtime, change = setup(name, maximum)
        interrupted = []

        def abandon_trace(frame, event, arg):
            if (event == 'call' and frame.f_code.co_name == 'read'
                    and Path(frame.f_code.co_filename) == tree / 'docweave' / 'source.py'):
                lease = frame.f_back.f_locals['lease']
                interrupted.append({'attempt': lease.attempt, 'time': clock.now()})
                raise SystemExit('explicit test interruption, not a retryable adapter failure')
            return abandon_trace

        try:
            for _ in range(maximum + 1):
                sys.settrace(abandon_trace)
                try:
                    worker(runtime).run_once()
                except SystemExit:
                    pass
                finally:
                    sys.settrace(None)
                clock.advance(settings.lease_seconds + 1)
            final = row(runtime, change)
            assert final['state'] == 'leased'
            assert final['error'] is None
            assert final['attempts'] == (maximum + 1 if variant == 'candidate' else 1)
            cases.append({'case': name, 'max_attempts': maximum,
                          'classification': 'abandonment_policy_unresolved', 'status': 'passed',
                          'injection': 'Trace raises SystemExit before actual source read; host catches it. No real process crash claimed.',
                          'interrupted_handlers': interrupted, 'final': final,
                          'assertions_passed': True})
        finally:
            runtime.stop()

        name = f'lower_settings_to{maximum}'
        root, clock, settings, runtime, change = setup(name, maximum + 1)
        for _ in range(maximum):
            assert worker(runtime).run_once().detail == 'ObjectConflict'
            clock.advance(settings.retry_seconds)
        before_restart = row(runtime, change)
        assert before_restart['state'] == 'pending'
        runtime.stop()
        replacement = Runtime(root, Settings(workers=2, max_attempts=maximum,
                                             lease_seconds=10, retry_seconds=5), clock=clock)
        try:
            assert replacement.source is not runtime.source
            assert replacement.store is not runtime.store
            assert replacement.queue is not runtime.queue
            assert row(replacement, change) == before_restart
            outcome = worker(replacement).run_once()
            final = row(replacement, change)
            assert outcome.detail == 'ObjectConflict'
            assert final['state'] == 'dead'
            assert final['attempts'] == maximum + 1
            cases.append({'case': name, 'old_max_attempts': maximum + 1,
                          'classification': 'inherited_lowered_setting_policy_unresolved',
                          'status': 'passed',
                          'new_max_attempts': maximum, 'same_root_reconstructed': True,
                          'before_restart': before_restart, 'result': result(outcome),
                          'final': final, 'assertions_passed': True})
        finally:
            replacement.stop()

    assert len(cases) == (20 if variant == 'candidate' else 14)
    dump(work.parent / f'{variant}-results.json', {'variant': variant, 'cases': cases,
                                                 'trace_contract': contract})



def driver(repository, output):
    repository = repository.expanduser()
    if repository.is_symlink() or not repository.is_dir():
        raise SetupError("--repository must name an existing directory, not a symlink")
    repository = repository.resolve(strict=True)
    if not (repository / ".git").is_dir() or (repository / ".git").is_symlink():
        raise SetupError("Expected a standalone fixture repository with local .git directory")
    output = output.expanduser().absolute()
    if output.exists() or output.is_symlink():
        raise SetupError(f"--output must be new; preserving existing path: {output}")
    output = output.resolve()
    if output == repository or repository in output.parents or output in repository.parents:
        raise SetupError("--output must be outside the source repository")

    before = fingerprint(repository)
    status = git(repository, "status", "--porcelain=v1", "--untracked-files=all").decode()
    if status:
        raise SetupError("Repository must have a clean worktree and index")
    commits = {"candidate": git(repository, "rev-parse", "HEAD").decode().strip(),
               "base": git(repository, "rev-parse", "HEAD^").decode().strip()}
    manifest = validate_fixture(repository, commits)
    if sys.version_info < (3, 11):
        raise SetupError("Python 3.11 or newer is required")

    output.mkdir(parents=True)
    (output / "audit-source.py").write_bytes(Path(__file__).read_bytes())
    dump(output / "source-before.json", before)
    dump(output / "input.json", {"repository": str(repository), "commits": commits,
                                  "python": sys.version, "manifest_variant": manifest["variant"]})
    executions = []
    results = []
    try:
        for variant, commit in commits.items():
            tree = output / f"{variant}-source"
            tree.mkdir()
            archive = git(repository, "archive", "--format=tar", commit)
            safe_export(archive, tree)
            inventory = manifest["sources"] if variant == "candidate" else manifest["base_sources"]
            contract = validate_export(tree, inventory)
            work = output / f"{variant}-state"
            work.mkdir()
            command = [sys.executable, "-I", "-B", str(output / "audit-source.py"),
                       "--child", str(tree), variant, str(work)]
            try:
                completed = subprocess.run(command, cwd=tree, text=True, capture_output=True,
                                           timeout=120,
                                           env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"})
            except subprocess.TimeoutExpired as error:
                executions.append({"variant": variant, "command": command,
                                   "status": "timeout", "timeout_seconds": error.timeout,
                                   "stdout": (error.stdout or b"").decode(errors="replace"),
                                   "stderr": (error.stderr or b"").decode(errors="replace")})
                raise
            record = {"variant": variant, "command": command, "returncode": completed.returncode,
                      "stdout": completed.stdout, "stderr": completed.stderr,
                      "trace_contract": contract}
            executions.append(record)
            if completed.returncode:
                raise RuntimeError(f"{variant} child probe failed; see execution.json")
            results.append(json.loads((output / f"{variant}-results.json").read_text()))
        counts = {v["variant"]: {"cases": len(v["cases"]),
                                 "passed": sum(c.get("status") == "passed" for c in v["cases"]),
                                 "skipped": sum(c.get("status") == "skipped" for c in v["cases"])}
                  for v in results}
        dump(output / "probe-results.json", {
            "commits": commits, "python": sys.version,
            "process_model": "variants sequential; each race is one process with shared adapters",
            "case_counts": counts, "results": results})
        dump(output / "execution.json", executions)
        return counts
    except Exception as error:
        dump(output / "failure.json", {"status": "setup_or_probe_failure", "error": str(error),
                                       "traceback": traceback.format_exc(),
                                       "budget_violation_inferred": False})
        raise
    finally:
        after = fingerprint(repository)
        dump(output / "source-after.json", after)
        dump(output / "execution.json", executions)
        status_after = git(repository, "status", "--porcelain=v1", "--untracked-files=all").decode()
        commits_after = {"candidate": git(repository, "rev-parse", "HEAD").decode().strip(),
                         "base": git(repository, "rev-parse", "HEAD^").decode().strip()}
        preservation = {"entries_compared": len(before),
                        "files_compared": sum("sha256" in entry for entry in before.values()),
                        "contents_modes_mtimes_unchanged": before == after,
                        "changed_paths": sorted(p for p in before.keys() | after.keys()
                                                 if before.get(p) != after.get(p)),
                        "git_status_before": status, "git_status_after": status_after,
                        "commits_before": commits, "commits_after": commits_after,
                        "read_access_times_asserted": False,
                        "note": "No source, index, ref, or global Git configuration writes requested."}
        dump(output / "preservation.json", preservation)
        if before != after or status_after or commits != commits_after:
            raise RuntimeError("Source preservation check failed; see preservation.json")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repository", type=Path,
                        help="existing frozen candidate Git repository with clean worktree")
    parser.add_argument("--output", type=Path,
                        help="new output directory; existing paths are preserved and rejected")
    parser.add_argument("--child", nargs=3, metavar=("TREE", "VARIANT", "WORK"),
                        help=argparse.SUPPRESS)
    args = parser.parse_args(argv)
    if sys.version_info < (3, 11):
        parser.error("Python 3.11 or newer is required")
    try:
        if args.child:
            tree, variant, work = args.child
            if variant not in {"candidate", "base"}:
                raise SetupError(f"unsupported child variant: {variant}")
            child(Path(tree), variant, Path(work))
            return 0
        if args.repository is None or args.output is None:
            parser.error("--repository and --output are required")
        counts = driver(args.repository, args.output)
    except Exception as error:
        print(f"budget audit setup/probe failure: {error}", file=sys.stderr)
        if args.child:
            traceback.print_exc()
        return 2
    print(json.dumps({"cases": counts, "source_preserved": True}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
