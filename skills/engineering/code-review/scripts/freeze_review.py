#!/usr/bin/env python3
"""Freeze review inputs without changing the source index, files, refs or objects."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import stat
import subprocess
import tempfile


class SnapshotError(Exception):
    pass


def git_result(repo, *args):
    environment = os.environ.copy()
    environment["GIT_OPTIONAL_LOCKS"] = "0"
    return subprocess.run(
        ["git", "-C", str(repo), *args], capture_output=True, check=False,
        env=environment,
    )


def git(repo, *args):
    result = git_result(repo, *args)
    if result.returncode:
        raise SnapshotError(result.stderr.decode(errors="replace").strip())
    return result.stdout


def commit(repo, ref):
    return git(repo, "rev-parse", "--verify", "--end-of-options",
               ref + "^{commit}").decode().strip()


def digest(data):
    return hashlib.sha256(data).hexdigest()


def git_optional(repo, *args):
    result = git_result(repo, *args)
    if result.returncode == 0:
        return result.stdout
    if result.returncode == 1:
        return None
    raise SnapshotError(result.stderr.decode(errors="replace").strip())


def source_index_path(repo):
    index_name = os.fsdecode(git(repo, "rev-parse", "--git-path", "index"))
    index_name = index_name.removesuffix("\n")
    index_path = Path(index_name)
    if not index_path.is_absolute():
        index_path = repo / index_path
    return Path(os.path.abspath(index_path))


def source_git_state(repo, recorded_index_path=None):
    active_index_path = source_index_path(repo)
    index_path = (Path(recorded_index_path) if recorded_index_path is not None
                  else active_index_path)
    try:
        with index_path.open("rb") as stream:
            index_mode = stat.S_IMODE(os.fstat(stream.fileno()).st_mode)
            index_sha256 = digest(stream.read())
    except FileNotFoundError:
        index_mode = index_sha256 = None
    head_ref = git_optional(
        repo, "symbolic-ref", "--quiet", "--no-recurse", "HEAD"
    )
    head_object = git_optional(
        repo, "rev-parse", "--verify", "--quiet", "HEAD"
    )
    head_commit = git_optional(
        repo, "rev-parse", "--verify", "--quiet", "HEAD^{commit}"
    )
    if head_commit is not None and head_object is None:
        raise SnapshotError("HEAD resolves to a commit but has no raw object ID")
    if head_commit is None:
        if head_ref is None:
            raise SnapshotError("Detached HEAD does not resolve to a commit")
        head_ref_name = os.fsdecode(head_ref).removesuffix("\n")
        if not head_ref_name.startswith("refs/heads/"):
            raise SnapshotError("Unborn HEAD must target a branch ref")
        ref_exists = git_optional(repo, "show-ref", "--verify", "--quiet",
                                  head_ref_name)
        if ref_exists is not None:
            raise SnapshotError("HEAD ref exists but does not resolve to a commit")
    return {
        "checkout_head_ref": (os.fsdecode(head_ref).removesuffix("\n")
                              if head_ref is not None else None),
        "checkout_head_object": (os.fsdecode(head_object).removesuffix("\n")
                                 if head_object is not None else None),
        "checkout_head": (os.fsdecode(head_commit).removesuffix("\n")
                          if head_commit is not None else None),
        "index_path": str(index_path),
        "active_index_path": str(active_index_path),
        "index_sha256": index_sha256,
        "index_mode": index_mode,
        "refs_sha256": digest(git(
            repo, "for-each-ref",
            "--format=%(refname)%00%(objectname)%00%(symref)"
        )),
    }


def tree(repo, ref):
    entries = {}
    for record in git(repo, "ls-tree", "-rz", "--full-tree", ref).split(b"\0"):
        if not record:
            continue
        info, path = record.split(b"\t", 1)
        mode, kind, oid = info.split()
        if kind != b"blob":
            raise SnapshotError("Submodules need a separate pinned review: " +
                                os.fsdecode(path))
        entries[os.fsdecode(path)] = (mode.decode(), oid.decode())
    return entries


def index(repo):
    entries = {}
    for record in git(repo, "ls-files", "--stage", "-z").split(b"\0"):
        if not record:
            continue
        info, path = record.split(b"\t", 1)
        mode, oid, stage = info.split()
        if stage != b"0":
            raise SnapshotError("Resolve or explicitly review conflicted entries: " +
                                os.fsdecode(path))
        if mode == b"160000":
            raise SnapshotError("Submodules need a separate pinned review: " +
                                os.fsdecode(path))
        entries[os.fsdecode(path)] = (mode.decode(), oid.decode())
    return entries


def blobs(repo, entries):
    return {path: (mode, git(repo, "cat-file", "blob", oid))
            for path, (mode, oid) in entries.items()}


def working(repo, entries, include_new):
    if any(record[:2] in (b"S ", b"s ") for record in git(
        repo, "ls-files", "-v", "-z"
    ).split(b"\0") if record):
        raise SnapshotError(
            "Sparse or skip-worktree entries need an explicit full export; "
            "absent working copies cannot be interpreted as deletions")
    paths = set(entries)
    if include_new:
        paths.update(os.fsdecode(p) for p in git(
            repo, "ls-files", "--others", "--exclude-standard", "-z"
        ).split(b"\0") if p)
    result = {}
    for name in sorted(paths):
        path = repo / name
        if any(parent.is_symlink() for parent in path.parents if parent != repo
               and repo in parent.parents):
            raise SnapshotError("Source path traverses a directory symlink: " + name)
        try:
            info = path.lstat()
        except FileNotFoundError:
            continue
        if stat.S_ISLNK(info.st_mode):
            result[name] = ("120000", os.fsencode(os.readlink(path)))
        elif stat.S_ISREG(info.st_mode):
            mode = "100755" if info.st_mode & 0o111 else "100644"
            result[name] = (mode, path.read_bytes())
        else:
            raise SnapshotError("Unsupported working-tree entry: " + name)
    return result


def describe(entries):
    return {path: {"mode": mode, "sha256": digest(data), "bytes": len(data)}
            for path, (mode, data) in sorted(entries.items())}


def materialize(root, entries):
    root.mkdir()
    for name, (mode, data) in entries.items():
        path = root / name
        if Path(name).is_absolute() or ".." in Path(name).parts:
            raise SnapshotError("Unsafe path in snapshot: " + name)
        if mode == "120000":
            target = os.fsdecode(data)
            resolved = Path(os.path.abspath(path.parent / target))
            if os.path.isabs(target) or root not in resolved.parents:
                raise SnapshotError(
                    "Source symlink leaves snapshot: " + name +
                    "; --context does not exempt source links. "
                    "Review the pinned link diff with frozen document context, "
                    "or obtain a safe export preserving link targets and modes.")
        elif mode not in ("100644", "100755"):
            raise SnapshotError("Unsupported file mode: " + mode)
        for parent in path.parents:
            if parent == root:
                break
            relative = str(parent.relative_to(root))
            if relative in entries:
                raise SnapshotError("File is also a parent directory: " + relative)
    for name, (mode, data) in entries.items():
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        if mode == "120000":
            path.symlink_to(os.fsdecode(data))
        else:
            path.write_bytes(data)
            path.chmod(0o755 if mode == "100755" else 0o644)


def readonly(root):
    for directory, _, filenames in os.walk(root, followlinks=False):
        for name in filenames:
            path = Path(directory) / name
            if not path.is_symlink():
                path.chmod(path.stat().st_mode & ~0o222)
    for directory, _, _ in os.walk(root, topdown=False, followlinks=False):
        Path(directory).chmod(0o555)


def scan(root):
    entries = {}
    for directory, names, filenames in os.walk(root, followlinks=False):
        for name in list(names):
            path = Path(directory) / name
            if path.is_symlink():
                filenames.append(name)
                names.remove(name)
        for name in filenames:
            path = Path(directory) / name
            relative = str(path.relative_to(root))
            if path.is_symlink():
                entries[relative] = ("120000", os.fsencode(os.readlink(path)))
            else:
                mode = "100755" if path.stat().st_mode & 0o111 else "100644"
                entries[relative] = (mode, path.read_bytes())
    return describe(entries)


def verify(output):
    manifest = json.loads((output / "manifest.json").read_text())
    for side in ("base", "candidate"):
        if scan(output / side) != manifest[side]:
            raise SnapshotError("Snapshot changed: " + side)
    if digest((output / "review.patch").read_bytes()) != manifest["patch_sha256"]:
        raise SnapshotError("Snapshot patch changed")
    expected_contexts = {
        record["copy"]: record["sha256"] for record in manifest["contexts"]
    }
    actual_contexts = {
        str(p.relative_to(output)): digest(p.read_bytes())
        for p in (output / "context").iterdir()
    }
    if actual_contexts != expected_contexts:
        raise SnapshotError("Snapshot context changed")
    return manifest


def verify_source(output):
    manifest = verify(output)
    expected = manifest.get("source_git_state")
    if not expected:
        raise SnapshotError("Snapshot has no source Git-state receipt")
    if manifest.get("schema", 0) >= 4 and "index_mode" not in expected:
        raise SnapshotError("Missing index_mode in the source Git-state receipt")
    actual = source_git_state(
        Path(manifest["source"]), expected.get("index_path")
    )
    changed = [
        f"{key}: {expected.get(key)!r} -> {actual.get(key)!r}"
        for key in actual if key != "index_mode" or key in expected
        if expected.get(key) != actual.get(key)
    ]
    if changed:
        raise SnapshotError("Source Git metadata changed: " + "; ".join(changed))
    return manifest


def freeze(args):
    repo = Path(git(args.repo, "rev-parse", "--show-toplevel").decode().strip()).resolve()
    output = Path(args.output).resolve()
    if output.exists() or output == repo or repo in output.parents:
        raise SnapshotError("Use a new snapshot directory outside the source repository")
    if args.mode in ("branch", "worktree") and not args.base:
        raise SnapshotError("--base is required for branch and worktree reviews")
    if args.mode in ("staged", "unstaged") and args.base:
        raise SnapshotError("staged/unstaged scopes have a fixed HEAD/index baseline")
    if args.mode != "branch" and args.head != "HEAD":
        raise SnapshotError("--head is only available for branch reviews")
    source_state = source_git_state(repo)
    head = commit(repo, args.head)
    base = head
    fixed = None
    if args.mode in ("branch", "worktree"):
        fixed = commit(repo, args.base)
        bases = git(repo, "merge-base", "--all", fixed, head).decode().splitlines()
        if len(bases) != 1:
            raise SnapshotError("Review needs one unambiguous merge-base")
        base = bases[0]
    before_index = index(repo) if args.mode != "branch" else None
    base_entries = blobs(repo, before_index if args.mode == "unstaged"
                         else tree(repo, base))
    if args.mode == "branch":
        candidate = blobs(repo, tree(repo, head))
    elif args.mode == "staged":
        candidate = blobs(repo, before_index)
    else:
        candidate = working(repo, before_index, args.mode == "worktree")

    contexts = []
    for name in args.context:
        source = Path(name).absolute()
        data = source.read_bytes()
        contexts.append((source, data))

    # A detected concurrent edit aborts instead of mixing source versions.
    # This is a consistency check, not an atomic filesystem lock.
    if args.mode != "branch":
        if commit(repo, "HEAD") != head or index(repo) != before_index:
            raise SnapshotError("HEAD or index changed during capture; retry")
        if args.mode != "staged":
            if working(repo, before_index, args.mode == "worktree") != candidate:
                raise SnapshotError("Working tree changed during capture; retry")
    if any(source.read_bytes() != data for source, data in contexts):
        raise SnapshotError("Context document changed during capture; retry")
    if source_git_state(repo) != source_state:
        raise SnapshotError("Source HEAD or raw Git index changed during capture; retry")
    changed = [
        {"path": p, "status": "A" if p not in base_entries else
         "D" if p not in candidate else "M"}
        for p in sorted(set(base_entries) | set(candidate))
        if base_entries.get(p) != candidate.get(p)
    ]
    if not changed:
        raise SnapshotError("The requested review scope is empty")
    output.parent.mkdir(parents=True, exist_ok=True)
    temporary = Path(tempfile.mkdtemp(prefix=".review-capture-", dir=output.parent))
    try:
        materialize(temporary / "base", base_entries)
        materialize(temporary / "candidate", candidate)
        (temporary / "context").mkdir()
        records = []
        for number, (source, data) in enumerate(contexts, 1):
            copy = f"context/{number:03}-{source.name}"
            (temporary / copy).write_bytes(data)
            records.append({"source": str(source), "copy": copy, "sha256": digest(data)})
        diff = subprocess.run(
            ["git", "diff", "--no-index", "--binary", "--no-ext-diff",
             "--no-textconv", "--", "base", "candidate"],
            cwd=temporary, capture_output=True, check=False,
        )
        if diff.returncode not in (0, 1):
            raise SnapshotError(diff.stderr.decode(errors="replace"))
        (temporary / "review.patch").write_bytes(diff.stdout)
        manifest = {
            "schema": 4, "mode": args.mode, "source": str(repo),
            "source_git_state": source_state,
            "fixed_commit": fixed, "base_commit": base, "head_commit": head,
            "changed_files": changed, "base": describe(base_entries),
            "candidate": describe(candidate), "contexts": records,
            "patch_sha256": digest(diff.stdout),
            "limitations": [
                "Capture checks consecutive reads; it does not lock a changing filesystem.",
                "Dependencies and ignored build outputs are not copied.",
                "Renames appear as their changed paths; every path remains accounted for.",
            ],
        }
        (temporary / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
        verify(temporary)
        if source_git_state(repo) != source_state:
            raise SnapshotError("Source HEAD or raw Git index changed during capture; retry")
        temporary.rename(output)
        readonly(output)
    finally:
        if temporary.exists():
            shutil.rmtree(temporary)
    return manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", default=".")
    parser.add_argument("--mode", choices=("branch", "staged", "unstaged", "worktree"))
    parser.add_argument("--base")
    parser.add_argument("--head", default="HEAD")
    parser.add_argument("--context", action="append", default=[])
    parser.add_argument("--output")
    checks = parser.add_mutually_exclusive_group()
    checks.add_argument("--check", metavar="SNAPSHOT")
    checks.add_argument("--check-source", metavar="SNAPSHOT")
    args = parser.parse_args()
    try:
        if args.check_source:
            manifest = verify_source(Path(args.check_source))
        elif args.check:
            manifest = verify(Path(args.check))
        else:
            if not args.mode or not args.output:
                parser.error("--mode and --output are required unless a check is used")
            manifest = freeze(args)
        print(json.dumps({"mode": manifest["mode"],
                          "changed_files": manifest["changed_files"],
                          "snapshot": (args.check_source or args.check
                                       or str(Path(args.output).absolute())),
                          "source_git_state_verified": bool(args.check_source),
                          "index_mode_verified": bool(args.check_source) and
                          manifest["source_git_state"].get("index_mode") is not None}))
    except (SnapshotError, OSError, ValueError) as error:
        parser.exit(1, str(error) + "\n")


if __name__ == "__main__":
    main()
