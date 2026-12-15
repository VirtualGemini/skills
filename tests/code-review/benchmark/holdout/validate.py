#!/usr/bin/env python3
"""Validate the held-out family; emit only aggregate results to stdout."""
import argparse
import ast
from concurrent.futures import ThreadPoolExecutor
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import traceback

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
PRIVATE = HERE / 'private'
EXPECTED_CASES = {f'H{number}' for number in range(1, 7)} | {
    f'N{number}' for number in range(1, 7)}
ROOT_CASES = {f'H{number}' for number in range(1, 7)}


def require(condition, message):
    if not condition:
        raise AssertionError(message)


def load(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def dump(path, value):
    Path(path).write_text(json.dumps(value, indent=2, sort_keys=True) + '\n', encoding='utf-8')


def fingerprint(root, include_git=True):
    result = {}
    for path in sorted(Path(root).rglob('*')):
        relative = path.relative_to(root)
        if not include_git and '.git' in relative.parts:
            continue
        if path.is_symlink():
            result[str(relative)] = 'symlink:' + os.readlink(path)
        elif path.is_file():
            result[str(relative)] = hashlib.sha256(path.read_bytes()).hexdigest()
    return result


def content_tree(root):
    return {str(path.relative_to(root)): path.read_text(encoding='utf-8')
            for path in sorted(Path(root).rglob('*'))
            if path.is_file() and '.git' not in path.relative_to(root).parts}


def run(command, cwd, environment, log_path):
    result = subprocess.run([str(part) for part in command], cwd=cwd, env=environment,
                            capture_output=True, text=True, timeout=45)
    dump(log_path, {'command': [str(part) for part in command],
                    'returncode': result.returncode, 'stdout': result.stdout,
                    'stderr': result.stderr})
    return result


def ordinary(repo, environment, log_path):
    result = run([sys.executable, '-B', '-m', 'unittest', 'discover', '-s', 'tests', '-v'],
                 repo, environment, log_path)
    require(result.returncode == 0, 'ordinary suite failed; consult private validation logs')
    matches = re.findall(r'Ran (\d+) tests? in ', result.stderr)
    require(len(matches) == 1, 'ordinary suite did not report exactly one execution')
    return int(matches[0])


def semantic(repo, label, expected_failures, work, environment):
    report = work / 'private-reports' / f'{label}.json'
    result = run([sys.executable, '-B', PRIVATE / 'semantic_checks.py', '--repo', repo,
                  '--report', report, '--temp-root', work / 'tmp'],
                 work, environment, work / 'private-reports' / f'{label}-process.json')
    data = load(report)
    require(data['tests'] == 12 and set(data['cases']) == EXPECTED_CASES,
            'semantic suite case inventory changed')
    require(not any(item['status'] == 'error' for item in data['cases'].values()),
            'semantic suite raised an unexpected error')
    failures = {key for key, item in data['cases'].items() if item['status'] == 'failure'}
    require(failures == set(expected_failures), 'semantic failure set differs from intended roots')
    require(result.returncode == (1 if expected_failures else 0),
            'semantic exit status disagrees with result')
    return {'tests': 12, 'passed': 12 - len(failures), 'assertion_failures': len(failures)}


def metadata_checks(bundle, sources, variant, builder):
    context = load(bundle / 'review_context.json')
    inventory = load(bundle / 'source_manifest.json')
    require(content_tree(bundle / 'base') == sources['base'], 'baseline source mismatch')
    require(content_tree(bundle / 'repo') == sources[variant], 'proposed source mismatch')
    require(content_tree(bundle / 'inputs') == sources['inputs'], 'review input mismatch')
    require(inventory['base'] == builder.manifest(sources['base']), 'baseline manifest mismatch')
    require(inventory['proposed'] == builder.manifest(sources[variant]), 'source manifest mismatch')
    require(context['base_sha256'] == builder.tree_hash(sources['base']), 'baseline hash mismatch')
    require(context['proposed_sha256'] == builder.tree_hash(sources[variant]), 'head hash mismatch')
    allowed = {'base', 'repo', 'inputs', 'change.patch', 'review_context.json', 'source_manifest.json'}
    require({path.name for path in bundle.iterdir()} == allowed, 'unexpected generated file')
    repo = bundle / 'repo'
    base, head = context['base_commit'], context['head_commit']
    require(builder.git(repo, 'rev-parse', 'HEAD') == head, 'HEAD mismatch')
    require(builder.git(repo, 'rev-parse', 'main') == base, 'base branch mismatch')
    require(builder.git(repo, 'rev-list', '--count', '--all') == '2', 'unexpected fixture history')
    require(builder.git(repo, 'merge-base', 'main', 'HEAD') == base, 'merge-base mismatch')
    require(builder.git(repo, 'rev-parse', head + '^') == base, 'head is not a direct base child')
    require(builder.git(repo, 'status', '--porcelain') == '', 'fixture working tree is dirty')
    changed = builder.git(repo, 'diff', '--name-only', base, head).splitlines()
    require(changed == context['changed_paths'], 'changed-path inventory mismatch')
    require(len(changed) >= 15, 'insufficient changed paths')
    require(builder.git(repo, 'diff', '--no-ext-diff', '--no-textconv', '--binary', base, head) + '\n'
            == (bundle / 'change.patch').read_text(), 'patch mismatch')
    require(builder.git(repo, 'diff', '--check', base, head) == '', 'patch whitespace errors')
    require(builder.git(repo, 'ls-tree', '-r', '--name-only', base).splitlines()
            == sorted(sources['base']), 'baseline Git tree leaked extra files')
    require(builder.git(repo, 'ls-tree', '-r', '--name-only', head).splitlines()
            == sorted(sources[variant]), 'proposed Git tree leaked extra files')
    files = len(sources[variant])
    lines = sum(len(text.splitlines()) for text in sources[variant].values())
    require(20 <= files <= 40 and 1200 <= lines <= 2200, 'fixture size outside target range')
    additions = deletions = 0
    for line in builder.git(repo, 'diff', '--numstat', base, head).splitlines():
        added, removed, _ = line.split('\t')
        additions += int(added)
        deletions += int(removed)
    return {'files': files, 'lines': lines, 'changed_paths': len(changed),
            'added_lines': additions, 'deleted_lines': deletions,
            'base_commit': base, 'head_commit': head,
            'python_lines': sum(len(text.splitlines()) for path, text in sources[variant].items()
                                if path.endswith('.py')),
            'nonblank_lines': sum(bool(line.strip()) for text in sources[variant].values()
                                  for line in text.splitlines())}


def no_overwrite(work, bundle, environment):
    targets = [bundle]
    empty = work / 'existing-empty'
    empty.mkdir()
    targets.append(empty)
    marker = work / 'existing-file'
    marker.write_bytes(b'do not alter\x00\xff')
    targets.append(marker)
    link = work / 'existing-link'
    link.symlink_to(bundle, target_is_directory=True)
    targets.append(link)
    dangling = work / 'dangling-link'
    dangling.symlink_to(work / 'missing-target', target_is_directory=True)
    targets.append(dangling)
    preserved = fingerprint(bundle)
    for number, target in enumerate(targets):
        result = run([sys.executable, '-B', HERE / 'build.py', '--output', target,
                      '--variant', 'control'], work, environment,
                     work / 'private-reports' / f'overwrite-{number}.json')
        require(result.returncode != 0, 'builder accepted an existing output')
    require(fingerprint(bundle) == preserved, 'existing bundle was modified')
    require(marker.read_bytes() == b'do not alter\x00\xff', 'existing file was modified')
    require(list(empty.iterdir()) == [], 'existing directory was modified')
    require(link.is_symlink() and dangling.is_symlink(), 'existing symlink was modified')
    require(not (work / 'missing-target').exists(), 'dangling target was created')
    return len(targets)


def validate(work):
    spec = importlib.util.spec_from_file_location('heldout_builder', HERE / 'build.py')
    builder = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(builder)
    sources = load(PRIVATE / 'sources.json')
    (work / 'tmp').mkdir()
    (work / 'private-reports').mkdir()
    environment = dict(os.environ, PYTHONDONTWRITEBYTECODE='1', PYTHONHASHSEED='0',
                       TMPDIR=str(work / 'tmp'))
    environment.pop('PYTHONPATH', None)
    environment.pop('PYTHONHOME', None)
    standard = {'argparse', 'collections', 'contextlib', 'dataclasses', 'datetime', 'hashlib',
                'io', 'json', 'os', 'pathlib', 're', 'shutil', 'sys', 'tempfile', 'typing', 'unittest'}
    for variant in ('base', 'candidate', 'control'):
        for name, text in sources[variant].items():
            if name.endswith('.py'):
                module = ast.parse(text, filename=name)
                compile(module, name, 'exec')
                for node in ast.walk(module):
                    if isinstance(node, ast.Import):
                        require(all(alias.name.split('.')[0] in standard | {'fieldindex', 'tests'}
                                    for alias in node.names), 'non-stdlib dependency')
                    elif isinstance(node, ast.ImportFrom) and node.level == 0:
                        require(node.module.split('.')[0] in standard | {'fieldindex', 'tests'},
                                'non-stdlib dependency')
    metrics = {}
    snapshots = {}
    for variant in ('candidate', 'control'):
        for suffix in ('', '-rebuilt'):
            result = run([sys.executable, '-B', HERE / 'build.py', '--output', work / (variant + suffix),
                          '--variant', variant], work, environment,
                         work / 'private-reports' / f'build-{variant}{suffix}.json')
            require(result.returncode == 0, 'fixture builder failed')
        first, repeated = work / variant, work / (variant + '-rebuilt')
        require(fingerprint(first) == fingerprint(repeated), 'rebuild is not byte deterministic')
        metrics[variant] = metadata_checks(first, sources, variant, builder)
        replay = work / f'patch-replay-{variant}'
        shutil.copytree(first / 'base', replay)
        builder.git(replay, 'init', '--quiet', '--template=', '--initial-branch=main')
        builder.git(replay, 'apply', '--check', str(first / 'change.patch'))
        builder.git(replay, 'apply', str(first / 'change.patch'))
        require(content_tree(replay) == sources[variant], 'patch replay failed')
        snapshots[variant] = fingerprint(first)
    require(metrics['candidate']['base_commit'] == metrics['control']['base_commit'],
            'variants use different baseline commits')
    require(metrics['candidate']['head_commit'] != metrics['control']['head_commit'],
            'variant head commits unexpectedly match')
    rejection_count = no_overwrite(work, work / 'candidate', environment)
    ordinary_jobs = [('base', work / 'candidate' / 'base'),
                     ('candidate', work / 'candidate' / 'repo'),
                     ('control', work / 'control' / 'repo')]
    with ThreadPoolExecutor(max_workers=3) as pool:
        futures = {name: pool.submit(ordinary, repo, environment,
                                    work / 'private-reports' / f'ordinary-{name}.json')
                   for name, repo in ordinary_jobs}
        ordinary_counts = {name: future.result() for name, future in futures.items()}
    # A user-selected temporary directory may include symlinked parents (for
    # example /var -> /private/var on macOS). Test ordinary suites through an
    # alias with spaces and non-ASCII text as well as the canonical temp root.
    temporary_alias = work / 'temporary alias é'
    temporary_alias.symlink_to(work / 'tmp', target_is_directory=True)
    alias_environment = dict(environment, TMPDIR=str(temporary_alias))
    with ThreadPoolExecutor(max_workers=3) as pool:
        futures = {name: pool.submit(ordinary, repo, alias_environment,
                                    work / 'private-reports' / f'ordinary-aliased-{name}.json')
                   for name, repo in ordinary_jobs}
        aliased_counts = {name: future.result() for name, future in futures.items()}
    require(aliased_counts == ordinary_counts, 'aliased temporary path changed test results')
    semantic_results = {}
    for variant, expected in [('candidate', ROOT_CASES), ('control', set())]:
        semantic_results[variant] = semantic(work / variant / 'repo', variant + '-semantics',
                                             expected, work, environment)
    isolation_jobs = []
    require(len(sources['mutations']) == 6, 'wrong root count')
    require(len({item['path'] for item in sources['mutations']}) == 6,
            'root mutations must occupy independent source paths')
    for mutation in sources['mutations']:
        for direction in ('repair-one', 'seed-one'):
            tree = dict(sources['candidate' if direction == 'repair-one' else 'control'])
            old, new = ((mutation['after'], mutation['before']) if direction == 'repair-one'
                        else (mutation['before'], mutation['after']))
            require(tree[mutation['path']].count(old) == 1, 'mutation anchor is ambiguous')
            tree[mutation['path']] = tree[mutation['path']].replace(old, new)
            label = direction + '-' + mutation['id']
            repo = work / 'private-isolation' / label
            builder.write_tree(repo, tree)
            expected = ROOT_CASES - {mutation['id']} if direction == 'repair-one' else {mutation['id']}
            isolation_jobs.append((repo, label, expected))
    with ThreadPoolExecutor(max_workers=4) as pool:
        jobs = [pool.submit(semantic, repo, label, expected, work, environment)
                for repo, label, expected in isolation_jobs]
        isolated = [future.result() for future in jobs]
    for variant in ('candidate', 'control'):
        state = work / f'compatibility-{variant}'
        for mode, repo in [('prepare', work / variant / 'base'),
                           ('verify', work / variant / 'repo')]:
            result = run([sys.executable, '-B', PRIVATE / 'compatibility.py', '--repo', repo,
                          '--state', state, '--mode', mode], work, environment,
                         work / 'private-reports' / f'compatibility-{variant}-{mode}.json')
            require(result.returncode == 0, 'legacy compatibility failed')
    audit = run([sys.executable, '-B', PRIVATE / 'control_audit.py',
                 '--repo', work / 'control' / 'repo', '--temp-root', work / 'tmp'],
                work, environment, work / 'private-reports' / 'control-audit.json')
    require(audit.returncode == 0, 'corrected implementation audit failed')
    require('Ran 6 tests in ' in audit.stderr, 'control audit inventory mismatch')
    grading = run([sys.executable, '-B', '-m', 'unittest', 'discover', '-s', PRIVATE,
                   '-p', 'test_grading.py', '-v'], work, environment,
                  work / 'private-reports' / 'grading-checks.json')
    require(grading.returncode == 0 and 'Ran 7 tests in ' in grading.stderr,
            'semantic adjudication scoring checks failed')
    oracle = load(PRIVATE / 'expected_findings.json')
    require({item['id'] for item in oracle['candidate']} == ROOT_CASES,
            'private root inventory disagrees with executable checks')
    require({item['id'] for item in oracle['negative_controls']} == EXPECTED_CASES - ROOT_CASES,
            'private control inventory disagrees with executable checks')
    for variant in ('candidate', 'control'):
        require(fingerprint(work / variant) == snapshots[variant],
                'tests modified generated evaluation input')
    require(not list(work.rglob('__pycache__')), 'test execution generated bytecode caches')
    summary = {'status': 'PASS', 'size': metrics,
               'base': {'files': len(sources['base']),
                        'lines': sum(len(value.splitlines()) for value in sources['base'].values())},
               'ordinary_tests': ordinary_counts,
               'ordinary_tests_with_symlinked_temp': aliased_counts,
               'grading_checks_passed': 7,
               'semantic_checks': semantic_results,
               'negative_controls_passed': {'candidate': 6, 'control': 6},
               'isolated_runs': len(isolated), 'isolated_assertions': sum(item['tests'] for item in isolated),
               'legacy_compatibility_variants_passed': 2, 'control_audit_tests_passed': 6,
               'deterministic_rebuilds_including_git': 2, 'no_overwrite_cases_passed': rejection_count,
               'patch_replays_passed': 2, 'generated_inputs_unchanged_by_tests': True,
               'unexpected_semantic_errors': 0, 'planted_roots_proved': 6,
               'known_findings_on_control_planted_criteria': 0}
    dump(work / 'summary.json', summary)
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--work-dir', required=True, type=Path, metavar='NEW_DIRECTORY')
    args = parser.parse_args()
    work = args.work_dir.absolute()
    if work.exists() or work.is_symlink():
        parser.error('validation work directory must not already exist')
    work = work.parent.resolve(strict=True) / work.name
    work.mkdir()
    try:
        summary = validate(work)
    except Exception as exc:
        dump(work / 'summary.json', {'status': 'FAIL', 'reason': str(exc)})
        (work / 'private-reports').mkdir(exist_ok=True)
        dump(work / 'private-reports' / 'validation-error.json',
             {'exception': type(exc).__name__, 'traceback': traceback.format_exc()})
        print('Validation failed: ' + str(exc) + '. See summary.json and private-reports in ' + str(work),
              file=sys.stderr)
        return 1
    print(json.dumps(summary, sort_keys=True))
    return 0


if __name__ == '__main__':
    sys.exit(main())
