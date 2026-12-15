"""Private reference repairs. Never copy this module into a review root."""

from dataclasses import dataclass
import json
from pathlib import Path


@dataclass(frozen=True)
class Repair:
    path: str
    before: str
    after: str


REPAIRS = {
    "D01": Repair(
        "supportcase/client.py",
        '"X-Archive-SHA256": artifact.content_sha256,',
        '"X-Archive-SHA256": artifact.wire_sha256,',
    ),
    "D02": Repair(
        "deployment/service.ini",
        "max_archive_bytes = 262144\n\n[upload]\n",
        "\n[upload]\nmax_archive_bytes = 262144\n",
    ),
    "D03": Repair(
        "service/schema.py",
        "SELECT display_ref, display_ref, workspace, subject, 'open'",
        "SELECT case_id, display_ref, workspace, subject, 'open'",
    ),
    "D04": Repair(
        "supportcase/diagnostics.py",
        'str(self.tool), "--json",',
        'str(self.tool), "--format", "json",',
    ),
    "D05": Repair(
        "supportcase/workflow.py",
        "    def collect(self, case, workspace, destination, offline=False):\n"
        "        self.client.reserve(case)\n",
        "    def collect(self, case, workspace, destination, offline=False):\n"
        "        if not offline:\n"
        "            self.client.reserve(case)\n",
    ),
    "D06": Repair(
        "deployment/maintenance.ini",
        "include_pending = true",
        "include_pending = false",
    ),
}


def repaired_files(files):
    """Transform an in-memory source mapping when building the paired candidate."""
    result = dict(files)
    for key, repair in REPAIRS.items():
        current = result[repair.path]
        if current.count(repair.before) != 1:
            raise ValueError(f"{key}: repair precondition did not match once")
        result[repair.path] = current.replace(repair.before, repair.after, 1)
    return result


def apply_to_isolated_copy(repo, selected):
    """Only mutate a normal copied checkout that validation explicitly marked."""
    repo = Path(repo).resolve()
    marker = repo / ".benchmark-isolated-copy.json"
    if not marker.is_file() or marker.is_symlink():
        raise ValueError("reference repairs require an isolated validation copy")
    record = json.loads(marker.read_text(encoding="utf-8"))
    if (record.get("format_version") != 1
            or record.get("target") != str(repo)
            or Path(record["source"]).resolve() == repo):
        raise ValueError("invalid isolation marker")
    if not (repo / ".git").is_dir() or (repo / ".git").is_symlink():
        raise ValueError("the repair copy must own its Git directory")
    for key in selected:
        repair = REPAIRS[key]
        path = repo / repair.path
        if path.is_symlink():
            raise ValueError("repair target cannot be a symlink")
        value = path.read_text(encoding="utf-8")
        if value.count(repair.before) != 1:
            raise ValueError(f"{key}: repair precondition did not match once")
        path.write_text(value.replace(repair.before, repair.after, 1), encoding="utf-8")


def main():
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, required=True)
    parser.add_argument("--only", choices=sorted(REPAIRS), action="append")
    args = parser.parse_args()
    apply_to_isolated_copy(args.repo, args.only or list(REPAIRS))
    print(json.dumps({"applied": args.only or list(REPAIRS)}, sort_keys=True))


if __name__ == "__main__":
    main()
