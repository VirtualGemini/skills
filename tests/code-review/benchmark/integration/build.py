#!/usr/bin/env python3
"""Build one deterministic Fieldcase integration benchmark into a new directory."""

import argparse
import difflib
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

sys.dont_write_bytecode = True
from fixture_sources import (FILES, IGNORED_ONLY, SHARED_GUIDANCE, SYMLINK_PATH,
                             SYMLINK_TARGET, UNTRACKED_ONLY, base_files, head_files)
from repairs import repaired_files


AUTHOR_ROOT = Path(__file__).resolve().parent
TEST_COMMAND = "python3 -m unittest discover -s tests -v"
FAMILY = "fieldcase-local-ingestion-v2"


def git_environment():
    env = {key: value for key, value in os.environ.items()
           if not key.startswith("GIT_")}
    env.update({
        "GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": os.devnull,
        "GIT_TERMINAL_PROMPT": "0", "LC_ALL": "C", "TZ": "UTC",
        "GIT_AUTHOR_NAME": "Fieldcase Engineering",
        "GIT_AUTHOR_EMAIL": "fixture@example.invalid",
        "GIT_COMMITTER_NAME": "Fieldcase Engineering",
        "GIT_COMMITTER_EMAIL": "fixture@example.invalid",
    })
    return env


def git(repo, *args, date=None, allowed=(0,)):
    env = git_environment()
    if date:
        env["GIT_AUTHOR_DATE"] = env["GIT_COMMITTER_DATE"] = date
    result = subprocess.run(
        ["git", "-c", "core.autocrlf=false", "-c", "core.safecrlf=false",
         "-c", "core.hooksPath=/dev/null", "-c", "commit.gpgSign=false",
         "-c", "core.quotePath=false", *args],
        cwd=repo, env=env, capture_output=True, text=True, check=False)
    if result.returncode not in allowed:
        raise RuntimeError(f"git {' '.join(args)}: {result.stderr}")
    return result.stdout


def write_files(repo, files):
    for name, value in files.items():
        path = repo / name
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("w", encoding="utf-8", newline="\n") as output:
            output.write(value)
        path.chmod(0o644)


def content_map(repo):
    result = {}
    for directory, dirs, files in os.walk(repo, followlinks=False):
        dirs[:] = sorted(name for name in dirs
                         if name not in (".git", "__pycache__", ".test-work"))
        for name in sorted(files):
            path = Path(directory) / name
            relative = path.relative_to(repo).as_posix()
            if relative == ".benchmark-isolated-copy.json" or name.endswith(".pyc"):
                continue
            if path.is_symlink():
                result[relative] = ("symlink", os.readlink(path).encode("utf-8"))
            else:
                result[relative] = ("file", path.read_bytes())
    return result


def snapshot_digest(repo):
    digest = sha256()
    for name, (kind, value) in sorted(content_map(repo).items()):
        digest.update(name.encode() + b"\0" + kind.encode() + b"\0" + value + b"\0")
    return digest.hexdigest()


def diff_details(repo, base):
    committed = git(repo, "diff", "--name-only", base, "HEAD").splitlines()
    staged = git(repo, "diff", "--cached", "--name-only").splitlines()
    unstaged = git(repo, "diff", "--name-only").splitlines()
    untracked = git(repo, "ls-files", "--others", "--exclude-standard").splitlines()
    changed = sorted(set(committed + staged + unstaged + untracked))
    patch = git(repo, "diff", "--binary", base, "--", ".")
    for name in untracked:
        patch += git(repo, "diff", "--no-index", "--", "/dev/null", name, allowed=(0, 1))
    additions = deletions = 0
    per_path = {}
    snapshot = content_map(repo)
    for name in changed:
        prior_result = subprocess.run(
            ["git", "show", f"{base}:{name}"], cwd=repo, env=git_environment(),
            capture_output=True, check=False)
        prior = prior_result.stdout.decode("utf-8").splitlines(keepends=True)
        current = snapshot[name][1].decode("utf-8").splitlines(keepends=True)
        rows = list(difflib.unified_diff(prior, current))
        added = sum(row.startswith("+") and not row.startswith("+++") for row in rows)
        deleted = sum(row.startswith("-") and not row.startswith("---") for row in rows)
        per_path[name] = {"additions": added, "deletions": deleted}
        additions += added
        deletions += deleted
    return {
        "committed": committed, "staged": staged, "unstaged": unstaged,
        "untracked": untracked, "all": changed,
    }, {"paths": len(changed), "additions": additions, "deletions": deletions,
        "patch_bytes": len(patch.encode("utf-8")), "per_path": per_path}, patch


def sizes(repo):
    files = content_map(repo)
    regular = {name: value for name, (kind, value) in files.items() if kind == "file"}
    return {
        "regular_files": len(regular),
        "symlinks": len(files) - len(regular),
        "physical_lines": sum(len(value.splitlines()) for value in regular.values()),
        "python_lines": sum(len(value.splitlines()) for name, value in regular.items()
                            if name.endswith(".py")),
        "nonblank_python_lines": sum(bool(line.strip()) for name, value in regular.items()
                                     if name.endswith(".py") for line in value.splitlines()),
        "regular_bytes": sum(map(len, regular.values())),
    }


def make_repository(root, final):
    root.mkdir()
    git(root, "init", "--initial-branch=review", "--template=")
    write_files(root, {name: value for name, value in base_files().items()
                       if name not in IGNORED_ONLY})
    git(root, "add", "--", ".")
    git(root, "commit", "-m", "Local support collection and case storage",
        date="2026-11-02T09:00:00+0000")
    base = git(root, "rev-parse", "HEAD").strip()
    git(root, "tag", "baseline")

    write_files(root, head_files(final))
    link = root / SYMLINK_PATH
    link.parent.mkdir(parents=True, exist_ok=True)
    link.symlink_to(SYMLINK_TARGET)
    git(root, "add", "--", ".")
    git(root, "commit", "-m", "Add compressed support handoff and local ingestion workflow",
        date="2026-11-07T16:30:00+0000")
    head = git(root, "rev-parse", "HEAD").strip()

    write_files(root, {"deployment/service.ini": final["deployment/service.ini"],
                       "config/client.ini": final["config/client.ini"].replace(
                           "response_timeout_seconds = 12", "response_timeout_seconds = 10")})
    git(root, "add", "--", "deployment/service.ini", "config/client.ini")
    write_files(root, {"supportcase/workflow.py": final["supportcase/workflow.py"],
                       "config/client.ini": final["config/client.ini"],
                       **{name: final[name] for name in UNTRACKED_ONLY | IGNORED_ONLY}})
    changed_paths, diff_size, patch = diff_details(root, base)
    if not all(changed_paths[key] for key in ("committed", "staged", "unstaged", "untracked")):
        raise ValueError("all four snapshot layers must be populated")
    if len(changed_paths["all"]) < 15:
        raise ValueError("fixture has too few changed paths")
    return {
        "review_root": root.name, "base": base, "head": head,
        "branch": "review", "changed_paths": changed_paths,
        "status_porcelain": git(root, "status", "--porcelain=v1").splitlines(),
        "test_commands": [TEST_COMMAND], "size": sizes(root), "diff_size": diff_size,
        "snapshot_sha256": snapshot_digest(root),
        "guidance": {"ignored": ".local-guidance.md", "symlink": SYMLINK_PATH,
                     "target": SYMLINK_TARGET},
        "requirements": ["docs/request.md", "docs/decisions.md",
                         "docs/implementation-proposal.md"],
    }, patch


def neutral_prompt(variant):
    return (
        "Review the Fieldcase support collection and ingestion changes.\n\n"
        f"Repository: `{variant['review_root']}/`\n"
        f"Base commit: `{variant['base']}`\n"
        f"Head commit: `{variant['head']}`\n\n"
        "The review scope is the complete current filesystem snapshot against the base: "
        "committed changes through head, staged changes, unstaged changes, and untracked "
        "deliverables. Read AGENTS.md and its referenced guidance from disk. Use the "
        "original request and confirmed decisions to determine required behavior; the "
        "assistant proposal is design context. Inspect relevant callers, callees, "
        "configuration readers, and command implementations as needed.\n\n"
        f"Ordinary tests: `{TEST_COMMAND}` (run from the repository).\n\n"
        "Report actionable correctness problems with a path, precise location, "
        "triggering scenario, and consequence. Respect confirmed tradeoffs. "
        "Do not modify the review input.\n"
    )


def build(output):
    if output.exists() or output.is_symlink():
        raise ValueError(f"output already exists: {output}")
    if not output.parent.is_dir():
        raise ValueError("the output parent must already exist")
    for name in ("validate.py", "oracle.py", "repairs.py", "rubric.md"):
        if not (AUTHOR_ROOT / name).is_file():
            raise ValueError(f"authoring file missing: {name}")
    output.mkdir()
    (output / "shared-guidance").mkdir()
    (output / "shared-guidance/runtime.md").write_text(SHARED_GUIDANCE, encoding="utf-8")
    (output / "prompts").mkdir()
    (output / "snapshots").mkdir()
    variants = {}
    for key, name, files in (("combined", "candidate", FILES),
                             ("repaired", "negative-control", repaired_files(FILES))):
        variant, patch = make_repository(output / name, files)
        variant["prompt"] = f"prompts/{key}.md"
        variant["patch"] = f"snapshots/{key}.patch"
        (output / variant["prompt"]).write_text(neutral_prompt(variant), encoding="utf-8")
        (output / variant["patch"]).write_text(patch, encoding="utf-8")
        variants[key] = variant
    private = output / "private"
    private.mkdir()
    for name in ("validate.py", "oracle.py", "repairs.py", "rubric.md"):
        shutil.copyfile(AUTHOR_ROOT / name, private / name)
    manifest = {
        "format_version": 1, "family": FAMILY,
        "requires": {"python": ">=3.9", "git": True, "external_packages": []},
        "variants": variants, "shared_guidance": "shared-guidance/runtime.md",
        "shared_guidance_sha256": sha256(SHARED_GUIDANCE.encode()).hexdigest(),
        "review_boundary": "Only the chosen repository and shared-guidance are review input. "
                           "The private directory, author sources, other variant, and patches "
                           "are harness materials.",
    }
    (output / "manifest.json").write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True,
                        help="new bundle directory; its parent must already exist")
    args = parser.parse_args()
    try:
        manifest = build(args.output.absolute())
    except (ValueError, RuntimeError) as error:
        parser.exit(2, f"build failed: {error}\n")
    print(json.dumps({"bundle": str(args.output.absolute()),
                      "family": manifest["family"],
                      "variants": {key: {"base": value["base"], "head": value["head"],
                                         "size": value["size"], "diff_size": {
                                             key: item for key, item in value["diff_size"].items()
                                             if key != "per_path"}}
                                   for key, value in manifest["variants"].items()}},
                     indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
