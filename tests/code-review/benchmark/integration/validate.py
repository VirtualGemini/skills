#!/usr/bin/env python3
"""Build disposable copies, run hidden contracts, and certify both variants."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

sys.dont_write_bytecode = True
from oracle import DEFECT_CODES, NEGATIVE_IDS


def run(command, cwd, timeout=120):
    env = {key: value for key, value in os.environ.items()
           if not key.startswith(("GIT_", "PYTHON"))}
    env.update({"PYTHONDONTWRITEBYTECODE": "1", "PYTHONHASHSEED": "0",
                "PYTHONNOUSERSITE": "1", "LC_ALL": "C", "TZ": "UTC",
                "GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": os.devnull,
                "GIT_TERMINAL_PROMPT": "0"})
    return subprocess.run(command, cwd=cwd, capture_output=True, text=True,
                          timeout=timeout, check=False, env=env)


def copy_repo(source, destination):
    shutil.copytree(source, destination, symlinks=True,
                    ignore=shutil.ignore_patterns(".test-work", "__pycache__", "*.pyc"))
    marker = {"format_version": 1, "source": str(source.resolve()),
              "target": str(destination.resolve())}
    (destination / ".benchmark-isolated-copy.json").write_text(
        json.dumps(marker, sort_keys=True) + "\n", encoding="utf-8")


def digest_tree(repo, include_git=False):
    digest = hashlib.sha256()
    for directory, dirs, files in os.walk(repo, followlinks=False):
        dirs[:] = sorted(name for name in dirs if name not in (".test-work", "__pycache__")
                         and (name != ".git" or include_git))
        for name in sorted(files):
            path = Path(directory) / name
            relative = path.relative_to(repo).as_posix()
            if relative == ".benchmark-isolated-copy.json" or name.endswith(".pyc"):
                continue
            kind = "symlink" if path.is_symlink() else "file"
            data = os.readlink(path).encode() if path.is_symlink() else path.read_bytes()
            digest.update(relative.encode() + b"\0" + kind.encode() + b"\0" + data + b"\0")
    return digest.hexdigest()


def tests(repo):
    result = run([sys.executable, "-B", "-m", "unittest", "discover", "-s", "tests", "-v"], repo)
    return {"returncode": result.returncode, "stdout": result.stdout,
            "stderr": result.stderr}


def oracle(private, repo, scenarios):
    command = [sys.executable, "-B", str(private / "oracle.py"), "--repo", str(repo)]
    for scenario in scenarios:
        command.extend(("--scenario", scenario))
    result = run(command, repo)
    if not result.stdout.strip():
        raise RuntimeError(f"oracle produced no JSON: {result.stderr}")
    payload = json.loads(result.stdout)
    payload["process_returncode"] = result.returncode
    if result.stderr:
        payload["stderr"] = result.stderr
    return payload


def repair(private, repo):
    result = run([sys.executable, "-B", str(private / "repairs.py"), "--repo", str(repo)], repo)
    if result.returncode:
        raise RuntimeError(f"repairs failed: {result.stdout}\n{result.stderr}")
    return json.loads(result.stdout)


def assert_expected(results, expected_outcome):
    for item in results:
        if expected_outcome == "defect":
            if item["outcome"] != "fail" or item.get("code") != DEFECT_CODES[item["id"]]:
                raise AssertionError(f"{item['id']} did not expose its expected defect: {item}")
        elif item["outcome"] != "pass":
            raise AssertionError(f"{item['id']} expected passing contract failed: {item}")


def git(repo, *args):
    result = run(["git", "-c", "core.hooksPath=/dev/null", "-c", "core.quotePath=false",
                  *args], repo)
    if result.returncode:
        raise AssertionError(f"Git inspection failed: {args}: {result.stderr}")
    return result.stdout


def verify_snapshot(bundle, repo, variant):
    check = {
        "committed": git(repo, "diff", "--name-only", variant["base"], "HEAD").splitlines(),
        "staged": git(repo, "diff", "--cached", "--name-only").splitlines(),
        "unstaged": git(repo, "diff", "--name-only").splitlines(),
        "untracked": git(repo, "ls-files", "--others", "--exclude-standard").splitlines(),
    }
    check["all"] = sorted(set(path for values in check.values() for path in values))
    if check != variant["changed_paths"]:
        raise AssertionError(f"manifest changed-path snapshot differs: {check}")
    if any(not check[key] for key in ("committed", "staged", "unstaged", "untracked")):
        raise AssertionError("all four Git snapshot layers must be populated")
    if "config/client.ini" not in set(check["staged"]) & set(check["unstaged"]):
        raise AssertionError("the overlapping staged/unstaged configuration is missing")
    if "deployment/maintenance.ini" not in check["untracked"]:
        raise AssertionError("the maintenance deliverable must be untracked")
    if git(repo, "rev-parse", "HEAD").strip() != variant["head"]:
        raise AssertionError("head does not match manifest")
    if digest_tree(repo) != variant["snapshot_sha256"]:
        raise AssertionError("filesystem snapshot does not match manifest")
    if not 20 <= variant["size"]["regular_files"] + variant["size"]["symlinks"] <= 40:
        raise AssertionError("unexpected repository file count")
    if not 1200 <= variant["size"]["physical_lines"] <= 2200:
        raise AssertionError("unexpected repository line count")
    if len(check["all"]) < 15 or variant["diff_size"]["additions"] < 200:
        raise AssertionError("review diff must be substantial")
    for name in git(repo, "ls-files").splitlines():
        if name.startswith("private/") or name in {"oracle.py", "repairs.py", "rubric.md"}:
            raise AssertionError("private authoring material leaked into review input")
    guidance = variant["guidance"]
    if git(repo, "check-ignore", guidance["ignored"]).strip() != guidance["ignored"]:
        raise AssertionError("local coding guidance must be ignored on disk")
    if not (repo / guidance["ignored"]).is_file():
        raise AssertionError("ignored coding guidance is absent")
    link = repo / guidance["symlink"]
    if not link.is_symlink() or os.readlink(link) != guidance["target"]:
        raise AssertionError("tracked guidance symlink differs")
    resolved = link.resolve(strict=True)
    if resolved != (bundle / "shared-guidance/runtime.md").resolve():
        raise AssertionError("guidance escaped the generated bundle")
    prompt = (bundle / variant["prompt"]).read_text(encoding="utf-8")
    if "untracked" not in prompt or "private/" in prompt or "D01" in prompt:
        raise AssertionError("neutral complete-snapshot prompt is missing")
    return {"categories": check, "symlink_within_bundle": True,
            "ignored_guidance_present": True, "manifest_snapshot_matches": True}


def validate(bundle, output):
    manifest = json.loads((bundle / "manifest.json").read_text(encoding="utf-8"))
    private = bundle / "private"
    defects = list(DEFECT_CODES)
    negatives = NEGATIVE_IDS
    if not output.parent.is_dir():
        raise ValueError("validation output parent must already exist")
    for variant in manifest["variants"].values():
        root = (bundle / variant["review_root"]).resolve()
        if output == root or root in output.parents:
            raise ValueError("validation output must not be inside a review repository")
    output.mkdir()
    shutil.copytree(bundle / "shared-guidance", output / "shared-guidance", symlinks=False)
    report = {"format_version": 1, "bundle": str(bundle), "variants": {}}
    source_digests = {}
    for key in ("combined", "repaired"):
        variant = manifest["variants"][key]
        source = bundle / variant["review_root"]
        before = digest_tree(source, include_git=True)
        snapshot = verify_snapshot(bundle, source, variant)
        isolated = output / (key + "-isolated")
        copy_repo(source, isolated)
        ordinary = tests(isolated)
        if ordinary["returncode"] != 0:
            raise AssertionError(f"ordinary tests failed before hidden checks for {key}")
        observed = oracle(private, isolated, defects + negatives)
        if key == "combined":
            assert_expected(observed["results"][:6], "defect")
            assert_expected(observed["results"][6:], "negative")
            from repairs import REPAIRS, apply_to_isolated_copy
            interventions = {}
            for defect in defects:
                single = output / ("repair-" + defect)
                copy_repo(source, single)
                apply_to_isolated_copy(single, [defect])
                single_observed = oracle(private, single, defects + negatives)
                for item in single_observed["results"]:
                    expected = "defect" if item["id"] in defects and item["id"] != defect else "pass"
                    assert_expected([item], expected)
                interventions[defect] = {"changed_path": REPAIRS[defect].path,
                                         "hidden": single_observed}
            observed["isolated_repairs"] = interventions
            repair(private, isolated)
            after_repair_tests = tests(isolated)
            if after_repair_tests["returncode"] != 0:
                raise AssertionError("ordinary tests failed after reference repairs")
            repaired_observed = oracle(private, isolated, defects + negatives)
            assert_expected(repaired_observed["results"][:6], "negative")
            assert_expected(repaired_observed["results"][6:], "negative")
            observed["after_repair_tests"] = after_repair_tests
            observed["after_repairs"] = repaired_observed
        else:
            assert_expected(observed["results"], "pass")
        after = digest_tree(source, include_git=True)
        if before != after:
            raise AssertionError(f"validation mutated source candidate {source}")
        source_digests[key] = before
        report["variants"][key] = {
            "source": str(source), "isolated": str(isolated),
            "source_digest": before, "snapshot": snapshot, "ordinary_tests": ordinary,
            "hidden": observed,
        }
        (output / (key + "-unittest.log")).write_text(
            ordinary["stdout"] + ordinary["stderr"], encoding="utf-8")
    repaired_copy = output / "combined-isolated"
    negative_copy = output / "repaired-isolated"
    if digest_tree(repaired_copy) != digest_tree(negative_copy):
        raise AssertionError("fully repaired copy must equal the separately built negative control")
    report["repaired_candidate_equivalence"] = True
    report["certified"] = True
    report["source_digests"] = source_digests
    (output / "results.json").write_text(json.dumps(report, indent=2, sort_keys=True) + "\n",
                                          encoding="utf-8")
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bundle", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    bundle = args.bundle.resolve()
    output = args.output.resolve()
    if output.exists() or output.is_symlink():
        parser.error(f"validation output already exists: {output}")
    if not (bundle / "private/oracle.py").is_file():
        parser.error("bundle private oracle is missing")
    try:
        report = validate(bundle, output)
    except (AssertionError, RuntimeError, ValueError, OSError, json.JSONDecodeError) as error:
        parser.exit(1, f"validation failed: {error}\n")
    print(json.dumps({"output": str(output), "certified": report["certified"],
                      "variants": list(report["variants"])}, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
