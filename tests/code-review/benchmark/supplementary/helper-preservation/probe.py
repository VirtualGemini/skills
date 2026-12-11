"""Exercise the unchanged helper in new mixed-state repositories only.

This mechanism check does not read any evaluation candidate or private data.
It neither attributes existing index drift nor changes the frozen skill.
"""
from pathlib import Path
import argparse
import datetime
import hashlib
import json
import os
import platform
import subprocess
import sys


parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--output', type=Path, required=True)
parser.add_argument('--helper', type=Path, required=True)
parser.add_argument('--repetitions', type=int, default=3)
args = parser.parse_args()
if args.repetitions < 1:
    parser.error('repetitions must be positive')
helper = args.helper.resolve()
expected_helper_sha = '2261eb04443ab08a43b67be58202c956425531e68a9ce3ee122eac6a59330f1a'
assert hashlib.sha256(helper.read_bytes()).hexdigest() == expected_helper_sha
root = args.output.resolve()
root.mkdir(exist_ok=False)
environment = os.environ.copy()
for key in ('GIT_DIR', 'GIT_WORK_TREE', 'GIT_INDEX_FILE', 'GIT_COMMON_DIR'):
    environment.pop(key, None)
environment.update({
    'GIT_CONFIG_NOSYSTEM': '1', 'GIT_CONFIG_GLOBAL': os.devnull,
    'GIT_OPTIONAL_LOCKS': '0', 'PYTHONDONTWRITEBYTECODE': '1',
    'GIT_AUTHOR_NAME': 'Helper Observation',
    'GIT_AUTHOR_EMAIL': 'helper-observation@example.invalid',
    'GIT_COMMITTER_NAME': 'Helper Observation',
    'GIT_COMMITTER_EMAIL': 'helper-observation@example.invalid',
})


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def inventory(path):
    result = {}
    for directory, dirs, files in os.walk(path, followlinks=False):
        for name in sorted(dirs + files):
            target = Path(directory) / name
            key = target.relative_to(path).as_posix()
            if target.is_symlink():
                result[key] = {'target': os.readlink(target), 'mode': target.lstat().st_mode & 0o777}
            elif target.is_file():
                result[key] = {'sha256': digest(target), 'mode': target.stat().st_mode & 0o777}
            elif target.is_dir():
                result[key] = {'directory': True, 'mode': target.stat().st_mode & 0o777}
    return result


def run(command):
    process = subprocess.run(command, env=environment, capture_output=True, text=True)
    # Preserve diagnostics without machine-local absolute path prefixes.
    return {
        'returncode': process.returncode,
        'stdout': process.stdout.replace(str(root), '<OUTPUT>'),
        'stderr': process.stderr.replace(str(root), '<OUTPUT>'),
    }


def git(repo, *command):
    result = run(['git', '-C', str(repo), *command])
    assert result['returncode'] == 0, result
    return result['stdout'].strip()


observations = []
for repetition in range(1, args.repetitions + 1):
    for mode in ('branch', 'staged', 'unstaged', 'worktree', 'external-link-rejection'):
        cell = root / (mode + '-r' + str(repetition))
        cell.mkdir()
        repo = cell / 'source'
        repo.mkdir()
        git(repo, 'init', '-q')
        (repo / '.gitignore').write_text('ignored.txt\n')
        (repo / 'ordinary.txt').write_text('base ordinary value\n')
        git(repo, 'add', '.gitignore', 'ordinary.txt')
        git(repo, 'commit', '-qm', 'ordinary base')
        base = git(repo, 'rev-parse', 'HEAD')
        (repo / 'ordinary.txt').write_text('candidate ordinary value\n')
        git(repo, 'add', 'ordinary.txt')
        git(repo, 'commit', '-qm', 'ordinary candidate')
        head = git(repo, 'rev-parse', 'HEAD')
        (repo / 'staged.txt').write_text('staged ordinary value\n')
        git(repo, 'add', 'staged.txt')
        (repo / 'ordinary.txt').write_text('unstaged ordinary value\n')
        (repo / 'new.txt').write_text('new ordinary value\n')
        (repo / 'ignored.txt').write_text('ignored ordinary value\n')
        if mode == 'external-link-rejection':
            (cell / 'outside.txt').write_text('ordinary external document\n')
            (repo / 'external.txt').symlink_to('../outside.txt')
            git(repo, 'add', 'external.txt')
        target = repo / 'staged.txt'
        observed_stat = target.stat()
        os.utime(target, ns=(observed_stat.st_atime_ns, observed_stat.st_mtime_ns + 3_000_000_000))
        before = inventory(repo)
        output = cell / 'snapshot'
        selected_mode = 'worktree' if mode == 'external-link-rejection' else mode
        command = [sys.executable, str(helper), '--repo', str(repo), '--mode', selected_mode,
                   '--output', str(output)]
        if selected_mode in ('branch', 'worktree'):
            command += ['--base', base]
        if selected_mode == 'branch':
            command += ['--head', head]
        capture = run(command)
        after_capture = inventory(repo)
        checks = []
        if capture['returncode'] == 0:
            checks = [run([sys.executable, str(helper), option, str(output)])
                      for option in ('--check', '--check-source')]
        after_checks = inventory(repo)
        expected_result = (capture['returncode'] != 0 and 'symlink' in capture['stderr'].lower()
                           and not output.exists()) if mode == 'external-link-rejection' else (
            capture['returncode'] == 0 and all(check['returncode'] == 0 for check in checks))
        observations.append({
            'case': cell.name, 'mode': mode, 'repetition': repetition,
            'capture': capture, 'checks': checks,
            'expected_result': expected_result,
            'source_inventory_equal_after_capture': before == after_capture,
            'source_inventory_equal_after_checks': before == after_checks,
            'index_equal_after_capture': before['.git/index'] == after_capture['.git/index'],
            'index_equal_after_checks': before['.git/index'] == after_checks['.git/index'],
            'inventory_entries': len(before),
            'inventory_before_sha256': hashlib.sha256(json.dumps(before, sort_keys=True).encode()).hexdigest(),
            'inventory_after_sha256': hashlib.sha256(json.dumps(after_checks, sort_keys=True).encode()).hexdigest(),
            'snapshot_published': output.exists(),
        })
receipt = {
    'schema_version': 1, 'observed_utc': datetime.datetime.now(datetime.timezone.utc).isoformat(),
    'helper_sha256': digest(helper), 'replay_source_sha256': digest(Path(__file__)),
    'git_version': run(['git', '--version'])['stdout'].strip(),
    'python_version': sys.version.split()[0], 'platform': platform.platform(),
    'repetitions': args.repetitions, 'all_repositories_new': True,
    'evaluation_or_private_material_read': False, 'frozen_helper_changed': False,
    'observations': observations,
    'limitations': [
        'Only ordinary files and the selected external-link boundary were checked on this host.',
        'Source timestamps were deliberately made stale; timestamp equality is not a recorded invariant.',
        'No evaluation actor or cause is identified; original run failures remain unchanged.',
        'No model quality, concurrency, general platform or adversarial atomicity claim follows.',
    ],
}
(root / 'PUBLIC_OBSERVATION.json').write_text(json.dumps(receipt, indent=2, sort_keys=True) + '\n')
print(json.dumps({
    'output': str(root / 'PUBLIC_OBSERVATION.json'), 'cases': len(observations),
    'expected_result_count': sum(x['expected_result'] for x in observations),
    'source_preserved_count': sum(x['source_inventory_equal_after_checks'] for x in observations),
    'raw_index_preserved_count': sum(x['index_equal_after_checks'] for x in observations),
}))
raise SystemExit(0 if all(x['expected_result'] and x['source_inventory_equal_after_checks'] for x in observations) else 1)
