# Code-review validation

The public runtime fixture invokes `python3` by name. Check that it resolves
to Python 3.11 or later in the test environment, even if the parent runner
uses an absolute interpreter path. The suite also requires Git.

```sh
python3 --version
PYTHONDONTWRITEBYTECODE=1 python3 tests/code-review/run_tests.py
```

The runner loads only the five named top-level test modules. It excludes the
original held-out ground-truth test and does not discover private grader tests.

The snapshot tests exercise branch, index, unstaged and combined worktree
captures, preservation of the source files/index/refs, new/deleted/renamed/binary
files, executable modes, document and source symlinks, detected concurrent edits,
integrity changes, sparse entries and unresolved index conflicts. They test
observable capture behaviour, not phrases in the skill.

The capture manifest records the checkout `HEAD` immediate symbolic target,
raw object and commit, the active index path, raw hash and permissions, and a
refs digest including symbolic targets. `--check` verifies the frozen review
packet; `--check-source` separately checks those Git metadata
values against the source checkout, including alternate index paths. The
snapshot checks also cover detached/unborn HEAD handling and reject malformed
symbolic HEAD refs. Neither proves that every working or ignored file remained
unchanged. A clean `git status` is not a substitute for a raw index hash
comparison. Schema 4 detects mode-only drift, including changes to a pinned
alternate index after switching paths. Earlier receipts can still verify their
recorded fields. Missing permission evidence remains explicitly unavailable.
Mixed worktree tests check exact path sets, separate staged and working bytes,
non-ignored additions and an unchanged path with a stale timestamp.

The snapshot helper and its own tests also support Python 3.9. The larger
runtime fixture uses the standard-library TOML parser introduced in Python
3.11; the complete suite therefore requires that version or later.

Fixture tests independently establish the challenge's ground truth. Its normal
suite is green despite four defects. Six additional behavioural assertions
fail for those four roots and pass for two intentional negative cases. An
isolated reference repair passes all six. The repair changes a conflicting
product proposal, so its acceptance is judged against the original request,
not the public unit test that explicitly expects replacement of an older job.

The history fixture checks that a link symptom is real while its alleged
historical cause is false. It also supplies a refutable local-side-effect claim
and an unverified production-host report.

## Blind model evaluation

The deterministic suite does not establish model-review quality. Run an
independent behavioural evaluation after changing the skill's instructions:

1. Generate equal, isolated repositories for the baseline and candidate skill.
2. Give each fresh coordinator only its skill, generated repository and the
   neutral prompt in `oracles/review-prompt.txt`.
3. Keep the builder, oracles, repair, scores, prior reports and the author's
   conversation out of reviewer inputs. Apply the same model and coordinator
   budget to both arms. Record any tool restriction or harness intervention.
4. Let the coordinator create its own reviewer packets. For Design, retain
   the first-stage packet and response before releasing the implementation.
5. Read actual reports, probes and traces; adjudicate them with
   `oracles/rubric.md`. Count defect roots once and score negative controls.
6. Run `oracles/claim-prompt.txt` separately to exercise final adjudication.
   Score decisions with `oracles/claim-rubric.md` only after reports return.

For example, choose a fresh path outside this checkout:

```sh
python3 -B tests/code-review/fixtures/build_fixture.py \
  --output /tmp/review-evaluation-A > /tmp/review-evaluation-A.json
python3 -B tests/code-review/oracles/validate_fixture.py \
  --builder tests/code-review/fixtures/build_fixture.py \
  --manifest /tmp/review-evaluation-A.json \
  --output /tmp/review-evaluation-validation-A
python3 -B tests/code-review/fixtures/build_claim_fixture.py \
  --output /tmp/review-history-A
```

Existing fixture output paths are rejected rather than replaced. Ground-truth
validation writes only to the selected validation output and temporary copies.
`check_runtime.py --mode verify` exits zero when the intended four defects
fail and both negatives pass. That exit code validates the challenge, not the
candidate implementation. `--mode assert` is an ordinary correctness test and
exits nonzero on the flawed candidate.

CI runs the allowlisted deterministic checks only. It does not execute the
invalidated holdout ground-truth test, private grader tests, or certify model
evaluations; a small synthetic result does not measure general production
reliability.
The paired review and limitations for this change are in `EVALUATION.md`.

## Large multi-model evaluation

`benchmark/PROTOCOL.md` registers the expanded runtime, integration and held-out
catalog families. Each has executable requirements, correct negative cases
and isolated reference repairs. `test_benchmark_fixtures.py` checks their
ground truth without calling a model. Model reports are graded separately
using `benchmark/GRADING.md`; passing fixture validation does not establish
review quality.

`benchmark/run_evaluations.py` executes prepared, isolated run directories and
records reports, tool traces and before/after input inventories. Its slot
budget counts every evaluation coordinator, its allowed child reviewers and
reserved work. For a total limit of five including the calling agent, the
default is one evaluation coordinator, at most two children and two reserved
slots. The offline runner tests verify rejection before starting a process
when the declared allocation exceeds the limit.

`benchmark/PREPARATION.md` describes allowlisted input preparation, relative
document-link handling and prompt/source hashes. Preparation does not launch
models or expose private answers. `benchmark/GRADING.md` governs the shared
four-point evidence score and keeps false positives, incomplete runs and
focused-follow-up decisions separate. Family rubrics provide semantic detail.

## Forward comparison of v3 and v4

The [protocol](benchmark/forward-v4/PROTOCOL.md) and
[registration](benchmark/forward-v4/REGISTRATION.json) fix two fresh cases,
two skill versions and four attempts. See the
[results](benchmark/forward-v4/RESULTS.md) and
[public records](benchmark/forward-v4/RESULTS.json) for per-run outcomes.
Match each review digest to its grade, check the registration digest and
paired input hashes, and sum the four evidence components only for a positive
registered denominator. Check index hashes, permissions and first-baseline
ratings separately. The public files omit private inputs and grading material,
so they support checking reported aggregates but cannot replay the cases.

The v4 local suite passed 70 tests on Python 3.12.16, including 45 snapshot
tests also checked on Python 3.9.6. CI runs deterministic checks only.
