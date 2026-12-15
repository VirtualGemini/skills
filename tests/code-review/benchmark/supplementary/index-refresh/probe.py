"""Reproduce index stat-cache refresh in newly created disposable Git repos.

No evaluation source, fixture, private grade or existing repository is read.
This investigates a possible mechanism, not the actor/cause of any review run.
"""
from pathlib import Path
import argparse
import datetime
import hashlib
import json
import os
import platform
import subprocess


parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--output', type=Path, default=Path(__file__).parent/'git-index-refresh-observation')
parser.add_argument('--repetitions', type=int, default=1)
arguments = parser.parse_args()
if arguments.repetitions < 1:
    parser.error('repetitions must be positive')
ROOT = arguments.output
ROOT.mkdir(exist_ok=False)
ENV = os.environ.copy()
for key in ('GIT_DIR', 'GIT_WORK_TREE', 'GIT_INDEX_FILE', 'GIT_COMMON_DIR'):
    ENV.pop(key, None)
ENV.update({
    'GIT_CONFIG_NOSYSTEM': '1',
    'GIT_CONFIG_GLOBAL': os.devnull,
    'GIT_OPTIONAL_LOCKS': '0',
    'GIT_AUTHOR_NAME': 'Index Observation',
    'GIT_AUTHOR_EMAIL': 'index-observation@example.invalid',
    'GIT_COMMITTER_NAME': 'Index Observation',
    'GIT_COMMITTER_EMAIL': 'index-observation@example.invalid',
})


def git(repo, arguments, environment=None):
    process = subprocess.run(['git', '-C', str(repo), *arguments], env=environment or ENV, capture_output=True)
    return {
        'arguments': arguments,
        'returncode': process.returncode,
        'stdout_sha256': hashlib.sha256(process.stdout).hexdigest(),
        'stdout_text': process.stdout.decode(errors='replace'),
        'stderr_text': process.stderr.decode(errors='replace'),
    }


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


cases = [
    ('status-locks-disabled', ['status', '--short'], '0'),
    ('status-locks-enabled', ['status', '--short'], '1'),
    ('diff-stat-locks-disabled', ['diff', '--stat'], '0'),
    ('diff-stat-locks-enabled', ['diff', '--stat'], '1'),
    ('status-global-no-optional-locks', ['--no-optional-locks', 'status', '--short'], '1'),
    ('explicit-index-refresh-locks-disabled', ['update-index', '--refresh'], '0'),
    ('diff-no-optional-locks', ['--no-optional-locks', 'diff', '--stat'], '0'),
    ('diff-refresh-disabled', ['-c', 'diff.autoRefreshIndex=false', 'diff', '--stat'], '0'),
    ('diff-plain', ['diff'], '0'),
    ('diff-name-status', ['diff', '--name-status'], '0'),
    ('diff-vs-head', ['diff', 'HEAD', '--stat'], '0'),
    ('diff-two-commits', ['diff', 'HEAD', 'HEAD', '--stat'], '0'),
    ('diff-cached', ['diff', '--cached', '--stat'], '0'),
    ('diff-vs-head-refresh-disabled', ['-c', 'diff.autoRefreshIndex=false', 'diff', 'HEAD', '--stat'], '0'),
]
results = []
repeated_cases = [(name+'-r'+str(repetition), command, setting, repetition)
                  for repetition in range(1, arguments.repetitions+1)
                  for name, command, setting in cases]
for name, command, setting, repetition in repeated_cases:
    repo = ROOT/name
    repo.mkdir()
    assert git(repo, ['init', '-q'])['returncode'] == 0
    target = repo/'ordinary.txt'
    target.write_text('unchanged ordinary content\n')
    assert git(repo, ['add', 'ordinary.txt'])['returncode'] == 0
    assert git(repo, ['commit', '-qm', 'initial ordinary content'])['returncode'] == 0
    index = repo/'.git/index'
    (ROOT/(name+'-before.index')).write_bytes(index.read_bytes())
    file_before = digest(target)
    index_before = digest(index)
    entries_before = git(repo, ['ls-files', '--stage', '-z'])
    head_before = git(repo, ['rev-parse', 'HEAD'])
    stat = target.stat()
    # Invalidate only the worktree stat cache while preserving content/mode.
    os.utime(target, ns=(stat.st_atime_ns, stat.st_mtime_ns+3_000_000_000))
    assert digest(target) == file_before and digest(index) == index_before
    environment = ENV.copy()
    environment['GIT_OPTIONAL_LOCKS'] = setting
    operation = git(repo, command, environment)
    index_after = digest(index)
    (ROOT/(name+'-after.index')).write_bytes(index.read_bytes())
    entries_after = git(repo, ['ls-files', '--stage', '-z'])
    head_after = git(repo, ['rev-parse', 'HEAD'])
    results.append({
        'case': name,
        'repetition': repetition,
        'command': operation,
        'git_optional_locks': setting,
        'index_before_sha256': index_before,
        'index_after_sha256': index_after,
        'raw_index_changed': index_before != index_after,
        'staged_entries_equal': entries_before['stdout_sha256'] == entries_after['stdout_sha256'],
        'working_content_equal': file_before == digest(target),
        'head_equal': head_before['stdout_sha256'] == head_after['stdout_sha256'],
        'working_mode_equal': (target.stat().st_mode & 0o777) == (stat.st_mode & 0o777),
    })
report = {
    'schema_version': 1,
    'observed_utc': datetime.datetime.now(datetime.timezone.utc).isoformat(),
    'git_version': subprocess.run(['git', '--version'], capture_output=True, text=True).stdout.strip(),
    'platform': platform.platform(),
    'all_repositories_new': True,
    'replay_source_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
    'repetitions': arguments.repetitions,
    'evaluation_sources_or_private_material_read': False,
    'results': results,
    'limitations': [
        'This confirms or refutes mechanisms on this host only; it does not identify any evaluation actor or operation.',
        'Known and cleanroom original preservation failures remain failures; no record is rewritten.',
        'Working-tree timestamps were deliberately changed before each observed Git command; no real workload is simulated.',
        'No model call, global Git configuration or installed plugin changed.',
    ],
}
(ROOT/'PUBLIC_OBSERVATION.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')
print(json.dumps({'output':str(ROOT/'PUBLIC_OBSERVATION.json'),'results':[{key:item[key] for key in ('case','raw_index_changed','staged_entries_equal','working_content_equal','head_equal')} for item in results]}))
