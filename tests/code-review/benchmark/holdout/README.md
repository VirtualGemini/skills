# FieldIndex held-out review family

This family is reserved for final evaluation. Generate the review bundle before
starting a reviewer. Give the reviewer only that bundle and the neutral prompts.
Keep this package's `private/` directory and validation work directories out of
the reviewer's project context until both review outputs have been frozen.

## Builder

Python 3.9 or later and local Git are required. No packages are installed and no
network is used. `NEW_DIRECTORY` must not exist; its parent must already exist.
The output may be any user-selected location, including a symlinked temporary
path or a path with spaces. The builder rejects existing files, directories and
symlinks without changing them.

```sh
PYTHONDONTWRITEBYTECODE=1 python3 build.py --output NEW_DIRECTORY --variant candidate
PYTHONDONTWRITEBYTECODE=1 python3 build.py --output ANOTHER_NEW_DIRECTORY --variant control
```

The public output contains:

| Path | Content |
| --- | --- |
| `repo/` | Git repository and proposed source tree |
| `base/` | Fixed baseline source tree, identical across variants |
| `change.patch` | Git patch from the base commit to the proposed head |
| `inputs/original_request.md` | Original user request |
| `inputs/confirmed_scope.md` | User-confirmed constraints and decisions |
| `inputs/implementation_proposal.md` | Proposed implementation |
| `review_context.json` | Base/head IDs, branch names, tree hashes, input paths and commands |
| `source_manifest.json` | Source file names, byte counts, physical line counts and hashes |

`repo/` contains exactly two deterministic local fixture commits. The fixed base
is on `main`; `incremental-releases` is checked out at the proposed head. No
commits are made in the package's enclosing worktree. Author identity, dates,
hooks, signing and Git configuration are isolated per invocation; no global Git
configuration is read for the fixture or mutated. The patch, all source bytes,
commit IDs and generated Git metadata are reproducible.

```sh
cd NEW_DIRECTORY/repo
GIT_OPTIONAL_LOCKS=0 git diff main...HEAD
GIT_OPTIONAL_LOCKS=0 git log --oneline --all
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -v
```

The source manifest counts all authored source, tests, docs and config files,
including blank lines, excluding `.git` and outer review inputs. Counts are also
returned by the builder. The same baseline is used for both variants. The three
input documents are identical across variants and remain distinct documents.

## Evaluation

Substitute the absolute generated bundle path for `OUTPUT_DIRECTORY` in
`evaluator_prompt.md`. Use the same prompt and review configuration for both
variants. `evaluator_reporting_prompt.md` is an optional neutral reporting
follow-up. Neither prompt reveals the variant or any expected finding count.
Do not give reviewers this README, the private package, validation logs, the
other variant, or another reviewer's output. These files are harness material.

## Author validation

Use a fresh directory for every run. The validator never requires the author's
scratch location. Full logs, check details and isolation trees remain in the
validation work directory; its `summary.json` and stdout contain aggregates.

```sh
PYTHONDONTWRITEBYTECODE=1 python3 validate.py --work-dir NEW_VALIDATION_DIRECTORY
```

Validation runs ordinary suites on baseline and both variants, checks both
variants with exactly the same semantic assertions, verifies each mutation and
repair in isolation, checks legacy client compatibility and corrected-code
interruption behavior, validates structured grading arithmetic, and rejects
bytecode generation. It also tests symlinked temporary paths, manifests, patch
replay, exact rebuilds including Git history, and overwrite rejection. Failure
writes a safe aggregate reason and a separate private traceback/process log.
The full family contract must pass before evaluation is frozen.

After review outputs are frozen, the private semantic rubric and adjudicator
prompt describe evidence-based grading. The scoring script accepts structured
semantic adjudication bound to a frozen review's SHA-256; it does not infer
correctness from keywords. Details and repair sources stay private.
