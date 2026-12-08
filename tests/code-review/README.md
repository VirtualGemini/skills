# Code-review validation

Run the deterministic checks with Python 3.9+ and Git:

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests/code-review -p 'test_*.py' -v
```

The snapshot tests exercise branch, index, unstaged and combined worktree
captures, preservation of the source files/index/refs, new/deleted/renamed/binary
files, executable modes, document and source symlinks, detected concurrent edits,
integrity changes, sparse entries and unresolved index conflicts. They test
observable capture behaviour, not phrases in the skill.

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

CI runs deterministic checks only. It does not run or certify model evaluations,
and a small synthetic result does not measure general production reliability.
The paired review and limitations for this change are in `EVALUATION.md`.
