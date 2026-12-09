# DocWeave runtime benchmark author bundle

This independent benchmark family builds a local durable document-processing
service with Python's standard library and Git. Keep this directory outside the
reviewed checkout: payload generation, oracle, repair implementation, validation
results, and human scoring rules are author/evaluator inputs.

The stable builder is `build_fixture.py`; the executable validator is
`validate.py`. Python 3.11+ is required. Verification used Python 3.12.16, matching
the evaluation runtime. Public commands resolve `python3` through PATH. There
is no package installation, real network, credential, global Git configuration
write, or author-worktree commit. The builder creates deterministic Git objects
inside each new fixture repository as part of the fixture format.

## Generate

```sh
python3 build_fixture.py --output /ABS/NEW_DIRECTORY --variant candidate
python3 build_fixture.py --output /ABS/NEW_CHECKPOINT_DIRECTORY --variant checkpoint
python3 build_fixture.py --output /ABS/NEW_COMPLETE_DIRECTORY --variant complete
```

Each output is the repository itself, on branch `review`, with a clean worktree.
An existing directory or symlink is rejected, including an empty directory. The
builder does not remove or reuse it. A failing old-Python version guard runs
before output creation. No other fixture, report, skill, or chat is consulted.

Builder stdout is JSON with `output`, `variant`, `base`, `head`, `tree`,
`manifest`, and `metrics`. Every variant uses the same baseline and candidate
commit. Checkpoint and complete add a follow-up commit after candidate.

The source manifest lives at `.git/benchmark-source-manifest.json` so its own
head/tree hashes cannot make tracked content self-referential. It contains:

- base, base tree, candidate, head, head tree, and focused review-base IDs;
- all base-to-head and review-base-to-head paths, status, modes, additions/deletions;
- public test command and relative working directory;
- every base/head source path with SHA-256, Git mode, and physical line count;
- total tracked files, lines, changed paths, additions, and deletions.

Commit identities and dates are fixed. The builder ignores global/system Git
configuration and templates, disables hooks and signing, fixes line-ending and
mode handling, and selects SHA-1 explicitly. Rebuilding in a different output
path yields identical commits, trees, and source-manifest bytes.

## Variants and prompts

`candidate` is the broad review input. Give the reviewer `review-prompt.md` and
only the generated repository. `checkpoint` is the focused follow-up input;
provide `focused-followup.md`, which carries the two earlier scenarios and asks
for exactly one bounded recheck. Its review base is the candidate commit. The
checkpoint contains one real resolution and one still-actionable earlier
scenario. `complete` is the clean control variant. Names inside generated
content describe product changes and approved decisions, never oracle outcomes.

The three labelled source documents are `docs/request.md`, `docs/decisions.md`,
and `docs/proposal.md`. Applicable user-approved delivery decisions appear in
`docs/review-scope.md`. Expected findings and private labels are absent from all
generated documentation and reviewer prompts.

## Validate

```sh
python3 validate.py --work-dir /ABS/NEW_VALIDATION_DIRECTORY
```

Validation refuses to overwrite its output. It builds candidate, checkpoint,
complete, and a duplicate candidate; verifies source hashes, Git identities,
cleanliness, scope, deletion/mode change, and deterministic rebuild; exports and
tests the baseline; checks existing-output preservation; and exercises all
behavior probes in fresh interpreters. Temporary public-test state remains under
the selected work directory. The validator writes `results.json`, public logs,
per-scenario evidence directories, seven isolated-repair source copies, and an
all-repairs reference source copy. Only generated variants are Git repositories;
isolation/reference copies are independent test inputs.

The generated public command is:

```sh
python3 -m unittest discover -s tests -v
```

Seven independent roots and six justified negative controls are described in
`SCORING.md`. `repairs.py` provides both pure payload repair and isolated source
repair functions. `oracle.py` accepts `--repository`, `--scratch` (new path), and
`--case` for author debugging; do not expose those files or invocations in a
reviewer task. Semantic evidence is produced by actual included local adapters,
not instruction matching or reviewer-output text matching.

## Verified delivery

Candidate: 36 tracked files, 1,263 lines; 20 changed paths, +306/-51 lines.
The diff includes source, tests, docs, configuration, deletion of the one-pass
entry point, and making the checkout launcher executable. The complete and
checkpoint variants also satisfy the requested size and breadth limits.

On Python 3.12.16: all 12 public suites passed (295 test executions). All 143
semantic probe outcomes matched their expectations: 77 root-probe executions and
66 negative-control executions. Each of seven isolated repairs changed only its
own desired-behavior outcome. The independent all-repairs copy and complete
variant passed all thirteen probes. Rebuild determinism and output preservation
passed. See the assigned scratch `validation-01/results.json` for raw evidence.

The scratch `prototype-candidate` is a preserved preliminary output and is not a
review input. The running evaluation uses the already frozen repositories from
`validation-01`. Four document headings were subsequently rewritten to follow
the repository's prose convention. This changes generated source and commit
hashes without changing executable code, requirements or line counts. New
builder outputs must not be described as byte-identical to those frozen inputs.
`FORMAT_HISTORY.json` records both versions and the exact affected paths.
Reruns of the original matrix reuse its frozen inputs rather than silently
switching to the new formatting. Fresh runs must record their actual manifests.
