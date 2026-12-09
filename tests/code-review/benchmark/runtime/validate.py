#!/usr/bin/env python3
"""Validate public tests, semantic probes, controls, and isolated repairs."""

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

from build_fixture import PUBLIC_TEST, VARIANTS, build, git
from oracle import CASES, CONTROLS, ROOTS
from repairs import CHECKPOINT_REPAIRS, REPAIRS, repair_repository

AUTHOR = Path(__file__).resolve().parent


class ValidationFailure(RuntimeError):
    pass


def check(condition, message):
    if not condition:
        raise ValidationFailure(message)


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def child_environment(temporary):
    env = dict(os.environ)
    env.update(PYTHONDONTWRITEBYTECODE="1", PYTHONNOUSERSITE="1",
               PYTHONHASHSEED="0", TMPDIR=str(temporary), LC_ALL="C", TZ="UTC")
    env.pop("PYTHONPATH", None)
    return env


def run(command, cwd, env, timeout=60):
    result = subprocess.run(command, cwd=cwd, env=env, capture_output=True,
                            text=True, timeout=timeout)
    return {"argv": command, "returncode": result.returncode,
            "stdout": result.stdout, "stderr": result.stderr}


def public_tests(repository, log, env):
    result = run(PUBLIC_TEST, repository, env)
    log.write_text(result["stdout"] + result["stderr"])
    check(result["returncode"] == 0, f"public tests failed: {repository}; see {log}")
    return {"argv": PUBLIC_TEST, "returncode": result["returncode"], "log": str(log)}


def probes(repository, scratch, env, expected_pass):
    results = {}
    scratch.mkdir()
    for identity in CASES:
        command = ["python3", str(AUTHOR / "oracle.py"), "--repository", str(repository),
                   "--scratch", str(scratch / identity), "--case", identity]
        process = run(command, repository, env, timeout=30)
        try:
            outcome = json.loads(process["stdout"])
        except ValueError as error:
            raise ValidationFailure(f"invalid probe response for {identity}: {process}") from error
        expected_status = "pass" if identity in expected_pass else "violated"
        expected_code = 0 if expected_status == "pass" else 1
        outcome["expected_status"] = expected_status
        outcome["returncode"] = process["returncode"]
        results[identity] = outcome
        (scratch / "outcomes.json").write_text(json.dumps(results, indent=2, sort_keys=True) + "\n")
        check(outcome["status"] == expected_status and process["returncode"] == expected_code,
              f"unexpected {repository.name}/{identity}: {outcome}; stderr={process['stderr']}")
    return results


def verify_manifest(repository):
    manifest_path = repository / ".git" / "benchmark-source-manifest.json"
    manifest = json.loads(manifest_path.read_text())
    check(git(repository, "rev-parse", "HEAD") == manifest["head"], "head identity differs")
    check(git(repository, "rev-parse", "HEAD^{tree}") == manifest["tree"], "tree identity differs")
    check(git(repository, "rev-parse", manifest["base"] + "^{tree}") == manifest["base_tree"],
          "base tree identity differs")
    tracked = set(git(repository, "ls-files").splitlines())
    check(tracked == set(manifest["sources"]), "tracked paths differ from source manifest")
    for path, item in manifest["sources"].items():
        file = repository / path
        check(digest(file) == item["sha256"], f"hash differs: {path}")
        check(len(file.read_text().splitlines()) == item["lines"], f"line count differs: {path}")
        mode = "100755" if file.stat().st_mode & 0o111 else "100644"
        check(mode == item["mode"], f"mode differs: {path}")
    observed = set(git(repository, "diff", "--name-only", "--no-renames",
                       manifest["base"], manifest["head"]).splitlines())
    check(observed == {item["path"] for item in manifest["changed_paths"]}, "changed paths differ")
    metrics = manifest["metrics"]
    check(20 <= metrics["tracked_files"] <= 40, "fixture file count is out of range")
    check(1200 <= metrics["lines"] <= 2200, "fixture line count is out of range")
    check(metrics["changed_paths"] >= 15, "fixture diff is too narrow")
    for prefix in ("docweave/", "tests/", "docs/", "config/"):
        check(any(path.startswith(prefix) for path in observed), f"no changed {prefix} path")
    check(any(item["status"] == "D" or item["old_mode"] != item["new_mode"]
              for item in manifest["changed_paths"]), "missing deletion or mode change")
    check(git(repository, "status", "--porcelain") == "", "generated source is dirty")
    git(repository, "fsck", "--no-reflogs")
    return manifest


def copy_source(source, target, manifest):
    target.mkdir()
    for path in manifest["sources"]:
        destination = target / path
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source / path, destination)


def export_base(repository, target, manifest):
    target.mkdir()
    for path in manifest["base_sources"]:
        destination = target / path
        destination.parent.mkdir(parents=True, exist_ok=True)
        text = git(repository, "show", f"{manifest['base']}:{path}") + "\n"
        destination.write_text(text)
        # Source payloads have one trailing newline; verify exact extraction.
        check(digest(destination) == manifest["base_sources"][path]["sha256"],
              f"base export changed bytes: {path}")


def validate(work, env):
    report = {"schema": 1, "status": "running", "defect_roots": len(ROOTS),
              "negative_controls": len(CONTROLS), "variants": {}, "isolation": {}}
    report_path = work / "results.json"

    def checkpoint():
        report_path.write_text(json.dumps(report, sort_keys=True, indent=2) + "\n")

    try:
        runtime = run(["python3", "-c", "import sys,json; print(json.dumps(list(sys.version_info[:3])))"],
                      work, env)
        version = json.loads(runtime["stdout"])
        check(tuple(version) >= (3, 11), "public python3 must resolve to Python 3.11+")
        report["python_version"] = version
        report["python_path"] = shutil.which("python3", path=env["PATH"])
        logs = work / "logs"
        logs.mkdir()
        generated, manifests = {}, {}
        for variant in VARIANTS:
            repository = work / variant
            generated[variant] = build(repository, variant)
            manifests[variant] = verify_manifest(repository)
            passes = set(CONTROLS)
            if variant == "checkpoint":
                passes.update(CHECKPOINT_REPAIRS)
            elif variant == "complete":
                passes.update(ROOTS)
            report["variants"][variant] = {
                "build": generated[variant],
                "public": public_tests(repository, logs / f"{variant}-public.txt", env),
                "probes": probes(repository, work / f"{variant}-evidence", env, passes),
            }
            verify_manifest(repository)
            checkpoint()
            print(f"{variant}: public PASS; semantic expectations PASS", flush=True)
        candidate = work / "candidate"
        manifest = manifests["candidate"]
        duplicate = work / "candidate-repeat"
        repeat = build(duplicate, "candidate")
        verify_manifest(duplicate)
        for identity in ("base", "head", "tree"):
            check(repeat[identity] == generated["candidate"][identity], f"nondeterministic {identity}")
        check((duplicate / ".git/benchmark-source-manifest.json").read_bytes()
              == (candidate / ".git/benchmark-source-manifest.json").read_bytes(),
              "nondeterministic manifest")
        report["deterministic_rebuild"] = {"status": "pass", "build": repeat}
        guard = run(["python3", str(AUTHOR / "build_fixture.py"), "--output", str(candidate)], work, env)
        check(guard["returncode"] != 0, "builder overwrote an existing output")
        verify_manifest(candidate)
        report["existing_output_preserved"] = True
        base = work / "base-source"
        export_base(candidate, base, manifest)
        report["base_public"] = public_tests(base, logs / "base-public.txt", env)
        for identity in ROOTS:
            isolated = work / f"isolation-{identity}"
            copy_source(candidate, isolated, manifest)
            repair_repository(isolated, (identity,))
            report["isolation"][identity] = {
                "public": public_tests(isolated, logs / f"isolation-{identity}-public.txt", env),
                "probes": probes(isolated, work / f"isolation-{identity}-evidence", env,
                                 set(CONTROLS) | {identity}),
            }
            checkpoint()
            print(f"{identity}: isolated repair changes exactly its intended outcome", flush=True)
        reference = work / "reference-repair"
        copy_source(candidate, reference, manifest)
        repair_repository(reference, ROOTS)
        report["reference_repair"] = {
            "public": public_tests(reference, logs / "reference-repair-public.txt", env),
            "probes": probes(reference, work / "reference-repair-evidence", env, set(CASES)),
        }
        report["focused_checkpoint"] = {
            "prompt": str(AUTHOR / "focused-followup.md"),
            "scenarios": {"existing_object_replay": report["variants"]["checkpoint"]["probes"]["R3"]["status"],
                          "configured_page_size": report["variants"]["checkpoint"]["probes"]["R7"]["status"]},
        }
        report["totals"] = {"public_suites": 12, "semantic_probes": 143,
                            "root_probe_runs": 77, "control_probe_runs": 66,
                            "isolated_repairs": len(ROOTS)}
        report["status"] = "pass"
        checkpoint()
        print(f"PASS: results at {report_path}", flush=True)
        return 0
    except BaseException as error:
        report["status"] = "fail"
        report["error"] = repr(error)
        checkpoint()
        raise


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--work-dir", required=True, type=Path,
                        help="new validation directory; existing paths are preserved")
    args = parser.parse_args(argv)
    work = args.work_dir.expanduser().absolute()
    if work.exists() or work.is_symlink():
        parser.error(f"work directory already exists; preserving it: {work}")
    work.mkdir(parents=True)
    temporary = work / "tmp"
    temporary.mkdir()
    return validate(work, child_environment(temporary))


if __name__ == "__main__":
    if sys.version_info < (3, 11):
        raise SystemExit("Python 3.11+ is required; use the evaluation runtime on PATH")
    raise SystemExit(main())
