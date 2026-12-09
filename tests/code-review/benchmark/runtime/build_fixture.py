#!/usr/bin/env python3
"""Build a new deterministic DocWeave Git repository; never overwrite outputs."""

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys

from baseline import baseline
from payload import FILES
from repairs import CHECKPOINT_REPAIRS, REPAIRS, apply_repairs

VARIANTS = ("candidate", "checkpoint", "complete")
PUBLIC_TEST = ["python3", "-m", "unittest", "discover", "-s", "tests", "-v"]
DATES = {"base": "2026-10-01T12:00:00+0000", "candidate": "2026-10-02T12:00:00+0000",
         "checkpoint": "2026-10-03T12:00:00+0000", "complete": "2026-10-04T12:00:00+0000"}


def git_environment():
    env = {key: value for key, value in os.environ.items() if not key.startswith("GIT_")}
    env.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_SYSTEM=os.devnull,
               GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_COUNT="0",
               GIT_AUTHOR_NAME="DocWeave Fixture", GIT_AUTHOR_EMAIL="fixture@example.invalid",
               GIT_COMMITTER_NAME="DocWeave Fixture", GIT_COMMITTER_EMAIL="fixture@example.invalid",
               LC_ALL="C", TZ="UTC")
    return env


def git(root, *args, input=None, date=None):
    env = git_environment()
    if date:
        env.update(GIT_AUTHOR_DATE=date, GIT_COMMITTER_DATE=date)
    command = ["git", "-c", "core.autocrlf=false", "-c", "core.filemode=true",
               "-c", "core.hooksPath=" + os.devnull, "-c", "commit.gpgsign=false",
               "-c", "core.attributesFile=" + os.devnull, *args]
    return subprocess.run(command, cwd=root, input=input, text=True, env=env,
                          check=True, capture_output=True).stdout.strip()


def write_payload(root, files, previous=(), executable=True):
    for path in set(previous) - set(files):
        (root / path).unlink()
    for path, content in sorted(files.items()):
        target = root / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8", newline="\n")
        target.chmod(0o755 if executable and path == "bin/docweave" else 0o644)


def snapshot(root, label, message, parent=None):
    git(root, "add", "--all")
    tree = git(root, "write-tree")
    args = ["commit-tree", tree]
    if parent:
        args += ["-p", parent]
    commit = git(root, *args, input=message + "\n", date=DATES[label])
    git(root, "update-ref", "refs/heads/review", commit)
    return commit, tree


def inventory(files, executable):
    return {path: {"sha256": sha256(text.encode()).hexdigest(),
                   "lines": len(text.splitlines()),
                   "mode": "100755" if executable and path == "bin/docweave" else "100644"}
            for path, text in sorted(files.items())}


def changes(root, first, last):
    statuses = {}
    for line in git(root, "diff", "--name-status", "--no-renames", first, last).splitlines():
        status, path = line.split("\t", 1)
        statuses[path] = {"path": path, "status": status}
    for line in git(root, "diff", "--numstat", "--no-renames", first, last).splitlines():
        added, deleted, path = line.split("\t", 2)
        statuses[path].update(added=int(added), deleted=int(deleted))
    for line in git(root, "diff", "--raw", "--no-renames", first, last).splitlines():
        info, path = line.split("\t", 1)
        old_mode, new_mode = info[1:].split()[:2]
        statuses[path].update(old_mode=old_mode, new_mode=new_mode)
    return [statuses[path] for path in sorted(statuses)]


def build(output, variant="candidate"):
    output = Path(output).expanduser().absolute()
    if output.exists() or output.is_symlink():
        raise FileExistsError(f"output already exists; preserving it: {output}")
    if variant not in VARIANTS:
        raise ValueError(variant)
    output.mkdir(parents=True)
    git(output, "init", "--quiet", "--initial-branch=review", "--object-format=sha1",
        "--template=")
    base_files = baseline(FILES)
    write_payload(output, base_files, executable=False)
    base, base_tree = snapshot(output, "base", "Keep the local sequential importer")
    write_payload(output, FILES, base_files)
    candidate, candidate_tree = snapshot(output, "candidate", "Add durable bounded document service", base)
    head, tree, head_files = candidate, candidate_tree, dict(FILES)
    if variant != "candidate":
        selected = CHECKPOINT_REPAIRS if variant == "checkpoint" else tuple(REPAIRS)
        head_files = apply_repairs(FILES, selected)
        if variant == "checkpoint":
            head_files["docs/review-scope.md"] += '''
## User-approved follow-up decisions

The owner approved interpreting a returned object receipt as accepted content,
including an identical existing object, and applying the validated
`poll_page_size` directly to each source poll. This follow-up targets those
two decisions. All previously confirmed product scope remains in effect.

For a focused follow-up, compare the prior service revision to HEAD. The source
manifest records that revision as `review_base` and preserves the original base.
'''
        else:
            head_files["docs/review-scope.md"] += '''
## User-approved delivery scope

The owner approved delivery under the confirmed decisions, including synchronous
shutdown, retained archives, generation-owned acknowledgements, inclusive input
limits, and reconstruction of local components for recovery checks. The original
request and proposal remain the accepted context for this delivery revision.
'''
        write_payload(output, head_files, FILES)
        message = ("Apply accepted replay and polling decisions" if variant == "checkpoint"
                   else "Apply accepted document service delivery decisions")
        head, tree = snapshot(output, variant, message, candidate)
    changed = changes(output, base, head)
    review_base = candidate if variant != "candidate" else base
    manifest = {
        "schema": 1, "family": "docweave-runtime", "variant": variant,
        "base": base, "base_tree": base_tree, "candidate": candidate,
        "head": head, "tree": tree, "review_base": review_base,
        "changed_paths": changed, "followup_changed_paths": changes(output, review_base, head),
        "test_commands": [{"cwd": ".", "argv": PUBLIC_TEST}],
        "sources": inventory(head_files, True), "base_sources": inventory(base_files, False),
        "metrics": {"tracked_files": len(head_files),
                    "lines": sum(len(text.splitlines()) for text in head_files.values()),
                    "changed_paths": len(changed),
                    "added_lines": sum(item["added"] for item in changed),
                    "deleted_lines": sum(item["deleted"] for item in changed)},
    }
    manifest_path = output / ".git" / "benchmark-source-manifest.json"
    manifest_path.write_text(json.dumps(manifest, sort_keys=True, indent=2) + "\n")
    if git(output, "status", "--porcelain"):
        raise RuntimeError("generated worktree is not clean")
    return {"output": str(output), "variant": variant, "base": base,
            "head": head, "tree": tree, "manifest": str(manifest_path),
            "metrics": manifest["metrics"]}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, help="new repository path (must not exist)")
    parser.add_argument("--variant", choices=VARIANTS, default="candidate")
    args = parser.parse_args(argv)
    try:
        result = build(args.output, args.variant)
    except (FileExistsError, ValueError) as error:
        parser.error(str(error))
    print(json.dumps(result, sort_keys=True, indent=2))
    return 0


if __name__ == "__main__":
    if sys.version_info < (3, 11):
        raise SystemExit("Python 3.11+ is required; use the evaluation runtime on PATH")
    raise SystemExit(main())
