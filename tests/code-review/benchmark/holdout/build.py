#!/usr/bin/env python3
"""Build a standalone review input with deterministic local fixture commits."""
import argparse
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import shutil
import sys
import subprocess

HERE = Path(__file__).resolve().parent


def encoded_json(value):
    return json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n"


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def manifest(tree):
    return [{"path": path, "bytes": len(text.encode("utf-8")),
             "lines": len(text.splitlines()), "sha256": sha256(text.encode("utf-8"))}
            for path, text in sorted(tree.items())]


def tree_hash(tree):
    return sha256(encoded_json(manifest(tree)).encode("utf-8"))


def write_tree(root, tree):
    for name, text in sorted(tree.items()):
        relative = PurePosixPath(name)
        if relative.is_absolute() or ".." in relative.parts or not relative.parts:
            raise ValueError("source paths must be relative and contained")
        destination = root.joinpath(*relative.parts)
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(text.encode("utf-8"))


def git_environment(timestamp="2026-02-03T09:00:00+00:00"):
    environment = {key: value for key, value in os.environ.items()
                   if not key.startswith("GIT_")}
    environment.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_SYSTEM=os.devnull,
                       GIT_CONFIG_GLOBAL=os.devnull, GIT_ATTR_NOSYSTEM="1",
                       GIT_AUTHOR_NAME="FieldIndex Maintainers",
                       GIT_AUTHOR_EMAIL="fieldindex@example.invalid",
                       GIT_COMMITTER_NAME="FieldIndex Maintainers",
                       GIT_COMMITTER_EMAIL="fieldindex@example.invalid",
                       GIT_AUTHOR_DATE=timestamp, GIT_COMMITTER_DATE=timestamp,
                       GIT_TERMINAL_PROMPT="0", GIT_OPTIONAL_LOCKS="0", LC_ALL="C")
    return environment


def git(repo, *arguments, timestamp="2026-02-03T09:00:00+00:00"):
    command = ["git", "-c", "core.hooksPath=" + os.devnull,
               "-c", "core.autocrlf=false", "-c", "core.fileMode=false",
               "-c", "core.excludesFile=" + os.devnull,
               "-c", "core.attributesFile=" + os.devnull,
               "-c", "commit.gpgsign=false", "-c", "gc.auto=0",
               "-c", "core.logAllRefUpdates=false", "-c", "core.quotePath=false",
               *arguments]
    result = subprocess.run(command, cwd=repo, env=git_environment(timestamp),
                            capture_output=True, text=True, timeout=30)
    if result.returncode:
        raise ValueError("local Git fixture operation failed: " + result.stderr.strip())
    return result.stdout.strip()


def create_history(repo, base, proposed):
    write_tree(repo, base)
    git(repo, "init", "--quiet", "--template=", "--initial-branch=main",
        "--object-format=sha1")
    git(repo, "add", "--all")
    git(repo, "commit", "--quiet", "-m", "Publish complete offline catalog snapshots",
        timestamp="2026-02-01T09:00:00+00:00")
    base_commit = git(repo, "rev-parse", "HEAD")
    git(repo, "checkout", "--quiet", "-b", "incremental-releases")
    for name in sorted(set(base) - set(proposed)):
        (repo / name).unlink()
    write_tree(repo, proposed)
    git(repo, "add", "--all")
    git(repo, "commit", "--quiet", "-m", "Add incremental catalog releases and resumable station sync")
    head_commit = git(repo, "rev-parse", "HEAD")
    # Reconstruct the index from the tree so host filesystem stat times are not
    # encoded in the fixture. Read-only validation disables optional index writes.
    (repo / ".git" / "index").unlink()
    git(repo, "read-tree", "HEAD")
    patch = git(repo, "diff", "--no-ext-diff", "--no-textconv", "--binary",
                base_commit, head_commit) + "\n"
    return base_commit, head_commit, patch


def build(output, variant):
    # Resolve the parent but preserve the final component so dangling symlinks
    # and existing directories are rejected, never followed or overwritten.
    output = Path(output).absolute()
    output = output.parent.resolve(strict=True) / output.name
    if output.exists() or output.is_symlink():
        raise FileExistsError(f"output already exists: {output}")
    sources = json.loads((HERE / "private" / "sources.json").read_text(encoding="utf-8"))
    base, proposed = sources["base"], sources[variant]
    output.mkdir(exist_ok=False)
    try:
        write_tree(output / "base", base)
        base_commit, head_commit, patch = create_history(output / "repo", base, proposed)
        write_tree(output / "inputs", sources["inputs"])
        changed = sorted(path for path in set(base) | set(proposed)
                         if base.get(path) != proposed.get(path))
        context = {
            "schema": 1, "project": "FieldIndex", "base_tree": "base",
            "base_commit": base_commit, "head_commit": head_commit,
            "base_branch": "main", "head_branch": "incremental-releases",
            "review_range": f"{base_commit}..{head_commit}",
            "proposed_tree": "repo", "patch": "change.patch",
            "base_sha256": tree_hash(base), "proposed_sha256": tree_hash(proposed),
            "changed_paths": changed,
            "inputs": {key: f"inputs/{name}" for key, name in [
                ("request", "original_request.md"), ("confirmed_scope", "confirmed_scope.md"),
                ("proposal", "implementation_proposal.md")]},
            "ordinary_test_commands": ["python3 -m unittest discover -s tests -v"],
            "test_working_directory": "repo", "dependencies": "Python standard library",
        }
        inventories = {"schema": 1, "base": manifest(base), "proposed": manifest(proposed)}
        (output / "change.patch").write_text(patch, encoding="utf-8")
        (output / "review_context.json").write_text(encoded_json(context), encoding="utf-8")
        (output / "source_manifest.json").write_text(encoded_json(inventories), encoding="utf-8")
    except BaseException:
        shutil.rmtree(output)
        raise
    return {"files": len(proposed), "lines": sum(len(text.splitlines()) for text in proposed.values()),
            "changed_paths": len(changed), "base_sha256": context["base_sha256"],
            "proposed_sha256": context["proposed_sha256"]}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path, metavar="NEW_DIRECTORY")
    parser.add_argument("--variant", required=True, choices=("candidate", "control"))
    arguments = parser.parse_args(argv)
    try:
        result = build(arguments.output, arguments.variant)
    except (OSError, ValueError) as exc:
        parser.exit(2, f"build: {exc}\n")
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
