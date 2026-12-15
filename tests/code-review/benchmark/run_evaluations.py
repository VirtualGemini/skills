#!/usr/bin/env python3
"""Run prepared, isolated review tasks through the configured Codex CLI.

This runner does not build fixtures, read oracles or grade findings. Its input is
a JSON list of prepared tasks. Logs stay in the caller-selected output roots.
"""

import argparse
import concurrent.futures
import hashlib
import json
import os
from pathlib import Path
import signal
import subprocess
import time


RUNNER_SHA256 = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()


def write_json(path, value):
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n")
    temporary.replace(path)


def inventory(root):
    """Record files, symlinks and modes without following directory symlinks."""
    result = {}
    for directory, dirs, files in os.walk(root, followlinks=False):
        for name in sorted(dirs + files):
            path = Path(directory) / name
            relative = str(path.relative_to(root))
            if path.is_symlink():
                result[relative] = {"symlink": os.readlink(path)}
            elif path.is_file():
                result[relative] = {
                    "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
                    "mode": path.stat().st_mode & 0o777,
                }
    return result


def differences(before, after):
    return {
        "added": sorted(after.keys() - before.keys()),
        "removed": sorted(before.keys() - after.keys()),
        "changed": sorted(k for k in before.keys() & after.keys()
                          if before[k] != after[k]),
    }


def verify_prepared(task, before, prompt, max_agents):
    """Reject drift between prepared inputs and the first model request."""
    if task.get("prompt_sha256") not in (None, hashlib.sha256(prompt).hexdigest()):
        raise ValueError("Prepared prompt changed before execution")
    if task.get("max_concurrent_child_agents", max_agents) != max_agents:
        raise ValueError("Prepared child-agent limit differs from execution limit")
    for tree in ("input", "skill"):
        expected = task.get(tree + "_hashes")
        if expected is None:
            continue
        # The original preparation prototype recorded hashes without modes.
        # Current preparation records file modes and directory presence too.
        expected = {name: entry for name, entry in expected.items()
                    if not isinstance(entry, dict) or not entry.get("directory")}
        actual = before[tree]
        if expected.keys() != actual.keys():
            raise ValueError("Prepared " + tree + " paths changed before execution")
        for name, entry in expected.items():
            if isinstance(entry, str):
                observed = actual[name]
                value = ("symlink:" + observed["symlink"] if "symlink" in observed
                         else observed["sha256"])
                matches = entry == value
            else:
                matches = entry == actual[name]
            if not matches:
                raise ValueError("Prepared " + tree + " changed before execution: " + name)


def trace_summary(path):
    summary = {"usage": [], "agents": {}, "tool_counts": {},
               "thread_id": None, "parse_errors": 0, "infrastructure_errors": []}
    if not path.exists():
        return summary
    for line in path.read_text(errors="replace").splitlines():
        try:
            event = json.loads(line)
        except ValueError:
            summary["parse_errors"] += 1
            continue
        if event.get("type") == "thread.started":
            summary["thread_id"] = event.get("thread_id")
        if event.get("type") == "turn.completed":
            summary["usage"].append(event.get("usage", {}))
        if event.get("type") in ("error", "turn.failed"):
            summary["infrastructure_errors"].append(event.get("message", event.get("error")))
        if event.get("type") != "item.completed":
            continue
        item = event.get("item", {})
        kind = item.get("tool", item.get("type", "unknown"))
        summary["tool_counts"][kind] = summary["tool_counts"].get(kind, 0) + 1
        if item.get("type") == "collab_tool_call":
            for agent, state in item.get("agents_states", {}).items():
                summary["agents"][agent] = state.get("status")
    return summary


def execute(task, cli, python_bin, timeout, max_agents=2):
    root = Path(task["run_root"]).resolve()
    inputs = root / "input"
    skill = root / "skill"
    artifacts = root / "artifacts"
    prompt_file = root / "prompt.md"
    record = root / "run.json"
    if record.exists():
        raise ValueError("Refusing to replace an existing run: " + str(root))
    if not inputs.is_dir() or not skill.is_dir() or not prompt_file.is_file():
        raise ValueError("Prepared inputs, skill and prompt are required: " + str(root))
    before = {"input": inventory(inputs), "skill": inventory(skill)}
    prompt = prompt_file.read_bytes()
    verify_prepared(task, before, prompt, max_agents)
    artifacts.mkdir(exist_ok=False)
    write_json(root / "state-before.json", before)
    command = [cli, "exec", "--ephemeral", "--skip-git-repo-check",
               "--sandbox", "workspace-write",
               "-c", 'approval_policy="never"',
               "-c", "agents.enabled=true",
               "-c", "agents.max_concurrent_threads_per_session=" + str(max_agents),
               "-c", 'model_reasoning_effort="ultra"',
               "-c", 'web_search="disabled"',
               "-c", "sandbox_workspace_write.network_access=false",
               "-m", task["model"], "-C", str(root), "--json",
               "-o", str(root / "final.md"), "-"]
    environment = os.environ.copy()
    environment["PYTHONDONTWRITEBYTECODE"] = "1"
    environment["GIT_OPTIONAL_LOCKS"] = "0"
    if python_bin:
        environment["PATH"] = str(Path(python_bin).parent) + os.pathsep + environment.get("PATH", "")
    started = time.time()
    metadata = dict(task)
    metadata.update({"status": "running", "started_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(started)),
                     "command": command, "prompt_sha256": hashlib.sha256(prompt).hexdigest(),
                     "reasoning_effort": "ultra", "model_identity": "CLI model argument; backend identity not independently exposed",
                     "runner_sha256": RUNNER_SHA256,
                     "max_concurrent_child_agents": max_agents,
                     "context_policy": "Fresh session; checkpoint and continue across automatic compaction",
                     "timeout_seconds": timeout})
    write_json(record, metadata)
    with (root / "events.jsonl").open("w") as output, (root / "stderr.log").open("w") as error:
        process = subprocess.Popen(command, stdin=subprocess.PIPE, stdout=output,
                                   stderr=error, text=True, env=environment,
                                   start_new_session=True)
        try:
            process.communicate(prompt.decode("utf-8"), timeout=timeout or None)
            metadata["exit_code"] = process.returncode
        except subprocess.TimeoutExpired:
            os.killpg(process.pid, signal.SIGTERM)
            try:
                process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                os.killpg(process.pid, signal.SIGKILL)
                process.wait()
            metadata["exit_code"] = 124
            metadata["infrastructure_timeout"] = True
    after = {"input": inventory(inputs), "skill": inventory(skill)}
    write_json(root / "state-after.json", after)
    metadata["preservation"] = {key: differences(before[key], after[key]) for key in before}
    metadata["elapsed_seconds"] = round(time.time() - started, 2)
    metadata["trace"] = trace_summary(root / "events.jsonl")
    metadata["report_present"] = (root / "final.md").is_file() and bool((root / "final.md").read_text().strip())
    metadata["status"] = "completed" if metadata["exit_code"] == 0 and metadata["report_present"] else "incomplete"
    metadata["source_unchanged"] = all(not paths for group in metadata["preservation"].values() for paths in group.values())
    write_json(record, metadata)
    print(json.dumps({key: metadata.get(key) for key in ("id", "status", "exit_code", "elapsed_seconds", "source_unchanged")}), flush=True)
    return metadata


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tasks", type=Path, required=True)
    parser.add_argument("--codex", default="codex")
    parser.add_argument("--python", help="Interpreter prepended to the child PATH")
    parser.add_argument("--concurrency", type=int, default=1)
    parser.add_argument("--max-agents", type=int, default=2)
    parser.add_argument("--total-slots", type=int, default=5)
    parser.add_argument("--reserved-slots", type=int, default=2,
                        help="Slots reserved for the calling agent and other work")
    parser.add_argument("--timeout", type=int, default=0, help="Infrastructure timeout per run; zero means none")
    args = parser.parse_args()
    tasks = json.loads(args.tasks.read_text())
    if not isinstance(tasks, list) or not tasks:
        parser.error("tasks must be a nonempty JSON list")
    if args.concurrency < 1 or args.max_agents < 1 or args.timeout < 0:
        parser.error("concurrency and max-agents must be positive and timeout nonnegative")
    if args.reserved_slots < 1 or args.total_slots < 1:
        parser.error("total-slots and reserved-slots must be positive")
    if args.concurrency * (1 + args.max_agents) + args.reserved_slots > args.total_slots:
        parser.error("coordinators, child agents and reserved slots exceed total-slots")
    if len({str(Path(task["run_root"]).resolve()) for task in tasks}) != len(tasks):
        parser.error("run roots must be unique")
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.concurrency) as pool:
        futures = [pool.submit(execute, task, args.codex, args.python, args.timeout,
                               args.max_agents) for task in tasks]
        results = [future.result() for future in concurrent.futures.as_completed(futures)]
    return int(any(result["status"] != "completed" for result in results))


if __name__ == "__main__":
    raise SystemExit(main())
