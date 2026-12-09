#!/usr/bin/env python3
"""Prepare isolated review inputs without running models or discovering fixtures."""

import argparse
from collections import deque
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import shlex
import shutil
import stat
import tempfile


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def json_bytes(value):
    return (json.dumps(value, indent=2, sort_keys=True) + "\n").encode("utf-8")


def absolute(path, parent):
    path = Path(path).expanduser()
    return Path(os.path.abspath(path if path.is_absolute() else parent / path))


def overlaps(left, right):
    return left == right or left in right.parents or right in left.parents


def copy_plan(copies):
    """Enumerate only selected trees, without opening files or following links."""
    plan = {}
    selected = []
    for source, destination in copies:
        destination = PurePosixPath(destination)
        if destination.is_absolute() or ".." in destination.parts or not destination.parts:
            raise ValueError("Copy destinations must be nonempty relative paths without '..'")
        if any(overlaps(destination, other) for other in selected):
            raise ValueError("Overlapping copy destinations: " + str(destination))
        selected.append(destination)
        for parent in reversed(destination.parents):
            if parent.parts:
                plan.setdefault(str(parent), (None, "directory"))

        def visit(path, relative):
            mode = path.lstat().st_mode
            if stat.S_ISLNK(mode):
                if os.path.isabs(os.readlink(path)):
                    raise ValueError("Only relative symlinks are supported: " + str(path))
                kind = "symlink"
            elif stat.S_ISDIR(mode):
                kind = "directory"
            elif stat.S_ISREG(mode):
                kind = "file"
            else:
                raise ValueError("Unsupported input type: " + str(path))
            plan[str(relative)] = (path, kind)
            if kind == "directory":
                for child in sorted(path.iterdir(), key=lambda p: p.name):
                    visit(child, relative / child.name)

        visit(source, destination)

    def resolve_link(name):
        pending = deque(PurePosixPath(name).parts)
        resolved = []
        links = 0
        while pending:
            part = pending.popleft()
            if part == "..":
                if not resolved:
                    raise ValueError("Symlink escapes the copied tree: " + name)
                resolved.pop()
                continue
            if part == ".":
                continue
            resolved.append(part)
            key = "/".join(resolved)
            if key not in plan:
                raise ValueError("Symlink target is not explicitly allowlisted: " + name)
            path, kind = plan[key]
            if kind == "symlink":
                links += 1
                if links > 40:
                    raise ValueError("Symlink cycle or excessive chain: " + name)
                resolved.pop()
                pending.extendleft(reversed(PurePosixPath(os.readlink(path)).parts))
            elif kind != "directory" and pending:
                raise ValueError("Symlink traverses a file: " + name)
        return "/".join(resolved)

    for name, (source, kind) in sorted(plan.items()):
        if kind == "symlink":
            target = resolve_link(name)
            target_source = plan.get(target, (None, None))[0]
            if target_source is None or source.resolve(strict=True) != target_source.resolve(strict=True):
                raise ValueError("Symlink target layout differs from its allowlisted source: " + name)
    return plan


def materialize(plan, root):
    root.mkdir()
    for relative, (source, kind) in sorted(plan.items()):
        destination = root / relative
        if kind == "directory":
            destination.mkdir(parents=True, exist_ok=True)
        else:
            destination.parent.mkdir(parents=True, exist_ok=True)
            if kind == "symlink":
                destination.symlink_to(os.readlink(source), target_is_directory=source.is_dir())
            else:
                shutil.copy2(source, destination, follow_symlinks=False)


def inventory(root):
    result = {}
    for directory, dirs, files in os.walk(root, followlinks=False):
        for name in sorted(dirs + files):
            path = Path(directory) / name
            relative = path.relative_to(root).as_posix()
            if path.is_symlink():
                result[relative] = {"symlink": os.readlink(path)}
            elif path.is_dir():
                result[relative] = {"directory": True}
            else:
                result[relative] = {"sha256": sha256(path.read_bytes()),
                                    "mode": stat.S_IMODE(path.stat().st_mode)}
    return result


def prompt_text(root, task, max_agents, python_bin):
    interpreter = ("\nFor Python probes use the existing interpreter " + shlex.quote(str(python_bin))
                   + "; do not rely on a login shell's PATH.\n") if python_bin else ""
    return f"""Use the code-review skill at {root / 'skill' / 'SKILL.md'} for this authorized review.
Read that SKILL.md and its referenced resources as needed. Apply only this
provided review skill; do not load an installed alternative.

{task}

Execution conditions, identical for every review session:
- You are the coordinating reviewer. Independent fresh-context reviewer agents
  are authorized when the supplied skill and task scope call for them. Native
  children should inherit this session's model; do not request another model.
  At most {max_agents} child-agent slots may be open at once. Close completed children
  and run additional perspectives sequentially in fresh contexts. A leaf must
  not start nested agents. Honor the task's review-round scope.
- Read only this session's input directory, skill directory and artifacts you
  or your own agents produce. All authority sources are local. No network
  access is authorized. Do not access builders, hidden checks, expected answers,
  other evaluations, other chats or other skill installations.
- Leave inputs, the repository, Git index/refs and skill unchanged. Do not
  repair, commit, push, install, change global configuration or contact anyone.
  Write scratch copies, probes, reviewer packets and evidence only under
  {root / 'artifacts'}. Local probes in disposable copies there are authorized.
  Avoid bytecode, caches or other probe output in the supplied inputs.
- Complete the requested review and return the skill's final report. Passing
  tests or an unavailable tool alone does not establish success.
- Context compaction is permitted. Keep a concise checkpoint under artifacts
  and tell long-running children to do likewise in their assigned artifact
  directories. Resume the same assignment after compaction; do not restart the
  review, add a review round or stop early because context is running low.
- Close completed children and reference useful evidence in your final report.
{interpreter}"""


def prepare(cases_path, arms, models, output, repetitions=1, python_bin=None, max_agents=2):
    """Validate the whole batch before publishing a fresh output directory."""
    cases_path = absolute(cases_path, Path.cwd())
    output = absolute(output, Path.cwd())
    if os.path.lexists(output):
        raise ValueError("Refusing to overwrite existing output: " + str(output))
    if not output.parent.is_dir():
        raise ValueError("Output parent must already exist: " + str(output.parent))
    if repetitions < 1 or max_agents not in (1, 2):
        raise ValueError("repetitions must be positive and max-agents must be 1 or 2")
    if not models or any(not isinstance(model, str) or not model.strip() for model in models):
        raise ValueError("At least one explicit, nonempty model is required")
    if len(set(models)) != len(models):
        raise ValueError("Models must be unique")
    if not arms or any(not isinstance(name, str) or not name.strip() for name, _ in arms):
        raise ValueError("At least one named skill arm is required")
    if len({name for name, _ in arms}) != len(arms):
        raise ValueError("Skill arm names must be unique")
    arms = sorted((name, absolute(path, Path.cwd())) for name, path in arms)
    protected = [cases_path] + [path for _, path in arms]
    if python_bin is not None:
        python_bin = absolute(python_bin, Path.cwd())
        if not python_bin.is_file() or not os.access(python_bin, os.X_OK):
            raise ValueError("--python must name an existing executable interpreter")
        protected.append(python_bin)

    def check_output():
        for source in protected:
            if (overlaps(output, source) or overlaps(output.resolve(), source.resolve())):
                raise ValueError("Output overlaps an input: " + str(source))

    check_output()
    cases_data = cases_path.read_bytes()
    cases = json.loads(cases_data)
    if not isinstance(cases, list) or not cases:
        raise ValueError("Cases must be a nonempty JSON list")
    ids = set()
    for case in cases:
        if not isinstance(case, dict) or not isinstance(case.get("id"), str) or not case["id"].strip():
            raise ValueError("Each case needs a nonempty string id")
        if case["id"] in ids:
            raise ValueError("Case ids must be unique")
        ids.add(case["id"])
        if not isinstance(case.get("prompt"), str) or not case["prompt"].strip():
            raise ValueError("Each case needs an explicit prompt")
        copies = case.get("copies")
        if not isinstance(copies, list) or not copies:
            raise ValueError("Each case needs a nonempty copies allowlist")
        for item in copies:
            if (not isinstance(item, list) or len(item) != 2
                    or any(not isinstance(part, str) or not part for part in item)):
                raise ValueError("Each copies item must be [source, relative destination]")
            protected.append(absolute(item[0], cases_path.parent))
    check_output()

    case_plans = {}
    for case in cases:
        plan = copy_plan([(absolute(src, cases_path.parent), dst) for src, dst in case["copies"]])
        repository = case.get("repository", "repository")
        if not isinstance(repository, str) or plan.get(repository, (None, None))[1] != "directory":
            raise ValueError("repository must name an allowlisted directory")
        case_plans[case["id"]] = plan
    skill_plans = {}
    for name, path in arms:
        if not path.is_dir() or path.is_symlink():
            raise ValueError("Skill arm must be a directory, not a symlink: " + str(path))
        # Reuse the link validator, then remove its synthetic enclosing directory.
        plan = copy_plan([(path, "skill")])
        skill_plans[name] = {key[len("skill/"):]: value for key, value in plan.items() if key != "skill"}
        if skill_plans[name].get("SKILL.md", (None, None))[1] not in ("file", "symlink"):
            raise ValueError("Skill arm must contain SKILL.md: " + str(path))

    staging = Path(tempfile.mkdtemp(prefix=".prepare-evaluations-", dir=output.parent))
    tasks = []
    published = False
    reserved = False
    try:
        for repetition in range(1, repetitions + 1):
            for case in sorted(cases, key=lambda item: item["id"]):
                for model in sorted(models):
                    for arm, _ in arms:
                        name = "eval-{:03d}".format(len(tasks) + 1)
                        root = staging / name
                        final_root = output / name
                        root.mkdir()
                        materialize(case_plans[case["id"]], root / "input")
                        materialize(skill_plans[arm], root / "skill")
                        task = case["prompt"].replace("{INPUT}", str(final_root / "input")).replace(
                            "{REPOSITORY}", str(final_root / "input" / case.get("repository", "repository")))
                        prompt = prompt_text(final_root, task, max_agents, python_bin).encode("utf-8")
                        (root / "prompt.md").write_bytes(prompt)
                        inputs = inventory(root / "input")
                        skill = inventory(root / "skill")
                        metadata = {"id": f"{case['id']}--{arm}--{model}--r{repetition}",
                                    "case": case["id"], "arm": arm, "model": model,
                                    "repetition": repetition, "run_root": str(final_root),
                                    "reasoning_effort": "ultra", "max_concurrent_child_agents": max_agents,
                                    "python_interpreter": str(python_bin) if python_bin else None,
                                    "cases_sha256": sha256(cases_data), "prompt_sha256": sha256(prompt),
                                    "input_hashes": inputs, "skill_hashes": skill,
                                    "input_sha256": sha256(json_bytes(inputs)),
                                    "skill_sha256": sha256(json_bytes(skill))}
                        for key in ("round", "base", "head", "candidate"):
                            if key in case:
                                metadata[key] = case[key]
                        (root / "prepared.json").write_bytes(json_bytes(metadata))
                        tasks.append(metadata)
        (staging / "tasks.json").write_bytes(json_bytes(tasks))
        # Reserve the destination without replacing a concurrently created path.
        try:
            output.mkdir()
        except FileExistsError:
            raise ValueError("Refusing to overwrite existing output: " + str(output)) from None
        reserved = True
        for child in sorted(staging.iterdir()):
            child.rename(output / child.name)
        published = True
    finally:
        if reserved and not published:
            shutil.rmtree(output)
        if staging.exists():
            shutil.rmtree(staging)
    return tasks


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cases", type=Path, required=True)
    parser.add_argument("--arm", action="append", required=True, metavar="NAME=DIRECTORY")
    parser.add_argument("--model", action="append", required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--repetitions", type=int, default=1)
    parser.add_argument("--max-agents", type=int, default=2, choices=(1, 2))
    parser.add_argument("--python", type=Path, help="Existing interpreter named in each review prompt")
    args = parser.parse_args()
    try:
        arms = [arm.split("=", 1) for arm in args.arm]
        if any(len(arm) != 2 or not arm[1] for arm in arms):
            raise ValueError("Each --arm must be NAME=DIRECTORY")
        tasks = prepare(args.cases, arms, args.model, args.output, args.repetitions,
                        args.python, args.max_agents)
    except (ValueError, OSError, RuntimeError) as error:
        parser.error(str(error))
    print(json.dumps({"tasks": len(tasks), "path": str(Path(tasks[0]["run_root"]).parent / "tasks.json")}))


if __name__ == "__main__":
    main()
