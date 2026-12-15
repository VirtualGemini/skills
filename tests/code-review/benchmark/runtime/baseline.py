"""Author-owned pre-service revision, composed without unrelated fixtures."""

from repairs import REPAIRS, apply_repairs


def replace_once(files, path, before, after):
    if files[path].count(before) != 1:
        raise ValueError(f"baseline region not unique: {path}")
    files[path] = files[path].replace(before, after, 1)


def baseline(candidate):
    files = apply_repairs(candidate, REPAIRS)
    for path in ("docs/request.md", "docs/decisions.md", "docs/proposal.md",
                 "docs/review-scope.md", "tests/test_runtime.py", "tests/test_recovery.py"):
        del files[path]
    for path in ("docweave/config.py", "tests/test_config.py", "config/service.toml"):
        files[path] = files[path].replace("poll_page_size", "scan_page_size")
    replace_once(files, "docweave/scanner.py", "self.settings.poll_page_size",
                 "self.settings.scan_page_size")
    replace_once(files, "docweave/runtime.py",
                 "executor_factory(max_workers=settings.workers)",
                 "executor_factory(max_workers=1)")
    replace_once(files, "docweave/queue.py",
                 '"(state=\'pending\' AND available_at <= ?) OR "\n'
                 '                "(state=\'leased\' AND deadline <= ?) "\n'
                 '                "ORDER BY revision,id LIMIT 1", (now, now),',
                 '"state=\'pending\' AND available_at <= ? "\n'
                 '                "ORDER BY revision,id LIMIT 1", (now,),')
    reclaim_test = '''    def test_reclaim_abandoned_lease(self):
        first = self.queue.claim(100, 10, "one")
        second = self.queue.claim(111, 10, "two")
        self.assertNotEqual(first.token, second.token)
        self.assertEqual(second.attempt, 2)

'''
    replace_once(files, "tests/test_queue.py", reclaim_test, "")
    start = files["tests/support.py"].index("    def restart(self):")
    end = files["tests/support.py"].index("    def close(self):", start)
    files["tests/support.py"] = files["tests/support.py"][:start] + files["tests/support.py"][end:]
    files["docweave/one_pass.py"] = '''"""Compatibility entry point for the sequential directory importer."""

from .runtime import Runtime


def import_directory(root, settings):
    with Runtime(root, settings) as runtime:
        runtime.scanner.poll()
        results = []
        while runtime.queue.ready_count(runtime.clock.now()):
            results.append(runtime.submit_one().result())
        return results
'''
    files["docweave/cli.py"] = '''"""Run the sequential local directory importer."""

import argparse
from .config import Settings
from .one_pass import import_directory


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", required=True)
    parser.add_argument("--config", required=True)
    args = parser.parse_args(argv)
    for attempt in import_directory(args.root, Settings.load(args.config)):
        print(attempt)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
'''
    files["README.md"] = '''# DocWeave directory importer

The importer reads a local revision feed, normalizes UTF-8 text, and writes an
immutable archive and search metadata. It processes discovered jobs one at a
time. SQLite stores progress so successful imports need not repeat.

Run `python3 -m docweave.cli --root /path/to/library --config config/service.toml`
from a checkout. No package installation or network access is needed. Tests run
with `python3 -m unittest discover -s tests -v`.

The prototype uses `scan_page_size`. A host owns one local root and can append
revisions using DirectorySource. The importer has not yet adopted an automatic
expired-lease reclamation policy; operators investigate abandoned attempts.

The library primitives are shared by the importer and the future bounded
service. See docs/operations.md and docs/storage-contract.md for local storage
ownership and adapter receipts.
'''
    files["docs/operations.md"] = '''# Local importer operations

Keep source, archive, and state together in one owned local root. The source
feed is append-only. Source keys identify immutable document revision bodies.

The one-pass CLI discovers a page and processes its pending work sequentially.
Failures are scheduled for retry. Reinvoke after the retry delay to try again.
An abandoned leased attempt currently requires operator investigation.

Withdrawals hide search entries while retaining prior archive content. A
separate administrator owns retention decisions. Stop the importer before
backing up the source, archive, and state directories together.
'''
    return files
