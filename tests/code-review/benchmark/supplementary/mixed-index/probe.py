"""Compare Git output and index preservation in disposable mixed worktrees."""
from argparse import ArgumentParser
from collections import Counter
from datetime import datetime, timezone
from hashlib import sha256
from pathlib import Path
import json
import os
import subprocess
import tempfile


# A tracked, unedited file gets a different timestamp. The other four files
# include a staged addition and two edits to the same path on opposite sides
# of the index. Each invocation gets its own new repository.
FILES = ('stat.txt', 'mixed.txt', 'untracked.txt', 'staged.txt', 'working.txt')
COMMANDS = {
    'patch': [],
    'stat': ['--stat'],
    'names': ['--name-only'],
    'name-status': ['--name-status'],
    'raw': ['--raw'],
    'head-stat': ['HEAD', '--stat'],
    'cached-stat': ['--cached', '--stat'],
    'stale-name-status': ['--name-status', '--', 'stat.txt'],
    'stale-quiet': ['--quiet', '--', 'stat.txt'],
}
MODES = ('default', 'disable-refresh', 'copied-index')


def digest(data):
    return sha256(data).hexdigest()


def file_state(path):
    return digest(path.read_bytes()), path.stat().st_mode & 0o777


def git(root, *args, index=None):
    env = {k: v for k, v in os.environ.items() if not k.startswith('GIT_')}
    env.update(GIT_CONFIG_NOSYSTEM='1', GIT_CONFIG_GLOBAL=os.devnull,
               GIT_OPTIONAL_LOCKS='0', GIT_AUTHOR_NAME='Local Test',
               GIT_AUTHOR_EMAIL='test@example.invalid', GIT_COMMITTER_NAME='Local Test',
               GIT_COMMITTER_EMAIL='test@example.invalid',
               GIT_AUTHOR_DATE='2025-01-01T00:00:00+00:00',
               GIT_COMMITTER_DATE='2025-01-01T00:00:00+00:00')
    if index is not None:
        env['GIT_INDEX_FILE'] = str(index)
    proc = subprocess.run(['git', '-C', str(root), *args], env=env,
                          capture_output=True, check=True)
    return proc.stdout


def setup(repo):
    repo.mkdir()
    git(repo, 'init', '-q', '-b', 'main')
    for name in ('stat.txt', 'mixed.txt', 'working.txt'):
        (repo / name).write_text('base\n')
    git(repo, 'add', 'stat.txt', 'mixed.txt', 'working.txt')
    git(repo, 'commit', '-qm', 'initial')
    (repo / 'mixed.txt').write_text('only staged\n')
    (repo / 'staged.txt').write_text('staged addition\n')
    git(repo, 'add', 'mixed.txt', 'staged.txt')
    (repo / 'mixed.txt').write_text('new unstaged edit\n')
    (repo / 'working.txt').write_text('unstaged only\n')
    (repo / 'untracked.txt').write_text('untracked\n')
    stale = repo / 'stat.txt'
    previous = stale.stat()
    os.utime(stale, ns=(previous.st_atime_ns, previous.st_mtime_ns + 5_000_000_000))
    assert stale.stat().st_mtime_ns != previous.st_mtime_ns
    index = repo / '.git/index'
    index.chmod(0o444)
    return index


def snapshot(repo):
    return (tuple(file_state(repo / name) for name in FILES),
            git(repo, 'ls-files', '--stage', '-z'), git(repo, 'rev-parse', 'HEAD'),
            git(repo, 'show-ref', '--head'), git(repo, 'ls-files', '--others',
                                                '--exclude-standard', '-z'))


def observe(folder, mode, case):
    repo = folder / 'repo'
    index = setup(repo)
    before = file_state(index)
    initial = snapshot(repo)
    assert before == file_state(index) and initial[-1] == b'untracked.txt\0'
    assert git(repo, 'show', ':stat.txt') == (repo / 'stat.txt').read_bytes() == b'base\n'
    assert git(repo, 'show', 'HEAD:stat.txt') == b'base\n'
    assert git(repo, 'show', ':mixed.txt') == b'only staged\n'
    assert git(repo, 'show', 'HEAD:mixed.txt') == b'base\n'
    copy = None
    options = []
    if mode == 'copied-index':
        copy = folder / 'temporary.index'
        copy.write_bytes(index.read_bytes())
    elif mode == 'disable-refresh':
        options = ['-c', 'diff.autoRefreshIndex=false']
    assert before == file_state(index)
    output = git(repo, *options, 'diff', *COMMANDS[case], index=copy)
    after = file_state(index)
    assert initial == snapshot(repo) and after == file_state(index)
    if case.startswith('stale-'):
        assert output in (b'', b'M\tstat.txt\n')
    else:
        assert b'mixed.txt' in output and b'untracked.txt' not in output
        assert (b'staged.txt' in output) == (case in ('head-stat', 'cached-stat'))
        assert (b'working.txt' in output) == (case != 'cached-stat')
    return (digest(output), before[0] != after[0], before[1] != after[1],
            b'stat.txt' in output)


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    output = parser.parse_args().output.resolve()
    if not __debug__ or output.exists():
        parser.error('Use a fresh output path and enable Python assertions.')
    observations = []
    for name, command in COMMANDS.items():
        measurements = {key: Counter() for key in MODES}
        for run in range(len(MODES)):
            trial = {}
            for key in MODES[run:] + MODES[:run]:
                with tempfile.TemporaryDirectory() as scratch:
                    trial[key] = observe(Path(scratch).resolve(), key, name)
            for mode, (hash_value, changed, mode_changed, listed) in trial.items():
                measurements[mode].update(
                    raw_changes=int(changed), mode_changes=int(mode_changed),
                    stale_listings=int(listed), different_output=int(hash_value != trial['default'][0]))
        observations.append(dict(case=name, args=['diff', *command], counts=measurements))
    receipt = dict(
        observed_utc=datetime.now(timezone.utc).isoformat(),
        git_version=subprocess.check_output(['git', '--version'], text=True).strip(),
        source_sha256=digest(Path(__file__).read_bytes()),
        optional_locks='0', repetitions=3, fresh_repositories=len(COMMANDS) * 9,
        files_modes_staged_entries_head_refs_untracked_unchanged=True,
        observations=observations,
        limitations=[
            'Local Git, ordinary repositories, deliberately stale timestamps, source index mode 0444.',
            'The initial probe assumed every listing would omit the timestamp-only file. That assertion failed. This measurement records its appearance explicitly.',
            'The copied-index case only covers the selected diff command. No claim about linked, sparse, split or alternate indexes, submodules, concurrent changes or other Git writes.',
            'No evaluation input or model was used. These observations cannot attribute changes in any review.',
        ],
    )
    with output.open('x') as f:
        json.dump(receipt, f, indent=2)
        f.write('\n')
    for mode in MODES:
        print(mode, sum((s['counts'][mode] for s in observations), Counter()))


if __name__ == '__main__':
    main()
