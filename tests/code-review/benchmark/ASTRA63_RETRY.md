# Separate retries after missing Astra 6.3 returns

This follow-up was defined after `new-006` exited with code 1 and no completed
turn or final report. At that point the first five new reviews had reports.
The first new reports had yet to be graded. Public supplemental grades for
`legacy-009` through `legacy-011` were already available. `legacy-008` had a
report and a failed grading attempt. These observations motivated the rule.

The eight [original reviews and fifteen assignments](ASTRA63_PROTOCOL.md) stay
in place. Their exclusions, denominators, failures and public records stand.
Retries are conditional on missing returns. List each retry beside its original
attempt, keep incomplete outcomes visible and distinguish a retry comparison
from any complete original pair. Reuse of a case adds no independent defects.

## Eligibility and order

1. Wait for the original review runner to exit with eight terminal records.
   In task order, retry each `incomplete` new review with a nonzero exit,
   no completed turn and no final report once. Use a new directory. Verify the
   prepared bytes, modes, skill, base, history, case and model. Substitute only
   the run path in the prompt. Preserve every original failure. No return means
   no grade.
2. After the original grading queue ends, consider the original grading jobs
   in their registered order. Permanently exclude quarantined `legacy-007`.
   Retry once only when a returned report has a completed turn, its grade
   attempt ended with a nonzero exit and no successful return, and the grader's
   input and skill inventories matched. Grade the same report. Keep the
   missing run endpoints for `legacy-013` explicit if applicable. A successfully
   returned grade, including a blocked assessment, is ineligible for a retry.
3. Grade each returned retry review once, in task order, in its own fresh
   context. For all grades keep the same instructions and scoring protocol,
   changing only the run and output paths. Give each grader only its assigned
   run, the registered public records and the applicable sealed material.
   No further retries. No result selection by score.

Use only `gpt-6.3-astra` at `ultra`, with the same frozen arms, runner and
protocol digests as the original series. Retain one serialized coordinator,
up to two child reviewers, one serialized leaf grader and the parent. The
configured maximum is five. The parent uses public execution metadata, child
lifecycle counts, public status and successful public grade files only. The
[isolation qualifications](ASTRA63_ISOLATION_DEVIATION.md) still apply.

No tuning, merge, installation or upstream publication follows from this work.
