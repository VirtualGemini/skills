"""Author-only, independently selectable reference repairs. Never emitted."""

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Repair:
    path: str
    before: str
    after: str


REPAIRS = {
    "R1": Repair(
        "docweave/queue.py",
        '"WHERE id=? AND state=\'leased\'",\n'
        '                (result_key, lease.change.identity),',
        '"WHERE id=? AND token=? AND state=\'leased\'",\n'
        '                (result_key, lease.change.identity, lease.token),',
    ),
    "R2": Repair(
        "docweave/runtime.py",
        "self._executor.shutdown(wait=False)",
        "self._executor.shutdown(wait=True)",
    ),
    "R3": Repair(
        "docweave/worker.py",
        '        if not receipt.created:\n            raise WriteNotAccepted(receipt.key)\n',
        '',
    ),
    "R4": Repair(
        "docweave/queue.py",
        "(state='leased' AND deadline < ?)",
        "(state='leased' AND deadline <= ?)",
    ),
    "R5": Repair(
        "tests/support.py",
        '        """Return the service attached to the harness\'s durable root."""\n'
        '        return self.runtime\n',
        '        """Reconstruct components against the existing durable root."""\n'
        '        self.runtime.stop()\n'
        '        self.runtime = self._open_runtime()\n'
        '        return self.runtime\n',
    ),
    "R6": Repair(
        "docweave/worker.py",
        '        previous = self.index.get(change.tenant, change.document)\n'
        '        if previous is not None:\n'
        '            self.store.delete(previous.archive_key)\n',
        '',
    ),
    "R7": Repair(
        "docweave/scanner.py",
        'limit = getattr(self.settings, "scan_page_size", 100)',
        'limit = self.settings.poll_page_size',
    ),
}

CHECKPOINT_REPAIRS = ("R3",)


def apply_repairs(files, selected):
    result = dict(files)
    for identity in selected:
        repair = REPAIRS[identity]
        if result[repair.path].count(repair.before) != 1:
            raise ValueError(f"repair {identity}: expected exactly one original region")
        result[repair.path] = result[repair.path].replace(repair.before, repair.after, 1)
    return result


def repair_repository(root, selected):
    """Edit only requested reference regions in an isolated source copy."""
    root = Path(root)
    paths = {REPAIRS[identity].path for identity in selected}
    original = {path: (root / path).read_text() for path in paths}
    result = apply_repairs(original, selected)
    for path, text in result.items():
        (root / path).write_text(text)
