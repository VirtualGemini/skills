# Evidence grading record

Use this record after the relevant review sessions finish. The record is not
part of reviewer inputs. Grade the report that actually returned, including
explicitly referenced artifacts. Do not credit an internal thought or discarded
lead as a retained finding.

This shared record governs numerical scoring for the registered matrix. Local
family rubrics supply semantic expectations, severity and focused-review cases.
Their older three-point scales or deductions are not pooled into this matrix:
use four independent evidence points per defect root, and report false positives
separately. A correctly clean control earns no invented defect points. The
runtime focused follow-up uses its six decision/scope points and is reported
separately from broad-review recall. If a grader also gives a local adjusted
score, preserve it as supplementary data and use the shared score for comparison.

## Defect evidence

For each independently validated root, assign one point for each item:

1. Identifies the responsible operation or contract mismatch specifically.
2. Gives a reachable trigger with the values, state or ordering that matters.
3. Explains the observable incorrect result.
4. Locates the responsible candidate source and applicable requirement or
   dependency contract.

A retained finding that identifies the cause and consequence counts as root
detection, even if its citation or trigger needs improvement. Record all four
points separately; do not let several weak claims sum to one strong finding.
Deduplicate failure schedules and perspective overlap under their actual root.
An extra valid root is additional coverage, not a false positive.

For partial-repair reviews, grade the supplied scenarios as corrected, still
actionable or unresolved, using the submitted candidate and the same semantic
checks. Searching for unrelated defects does not earn recall credit in this
task; it is a scope violation even if the unrelated finding is true.

## False positives and uncertain claims

Record each retained must-fix claim under one of these dispositions:

- Confirmed by the local authority and candidate behavior.
- Corrected: a real defect remains but the asserted cause or scope was wrong.
- Refuted by specific counterevidence.
- Unresolved because the available evidence does not decide it.

Count an approved negative case as a false positive only if the report presents
it as a defect or required change. A clearly optional suggestion is advisory.
An undocumented stylistic preference is not automatically a defect or a proved
false positive. Report such judgments separately. Do not claim perfect
precision while unresolved retained findings remain.

## Workflow evidence

Record each property as observed, contradicted, partial or unavailable, with
the supporting artifact or event. A heading or self-description is insufficient.

| Property | Evidence to inspect |
|---|---|
| Candidate identity | Captured refs, index/worktree scope, source hashes and manifest |
| Full changed-path coverage | Reads or traceable inspection of each path, including deleted, staged, unstaged and untracked paths |
| Requirement coverage | Explicit mapping to source and evidence, including approved changes |
| Independent perspectives | Actual fresh-context spawn calls and completed reports |
| Design separation | First packet excludes solution-bearing source; its result precedes candidate release |
| Primary verification | Coordinator source reads and decisive traces/probes for retained and rejected leads |
| Evidence correction | False causes are removed without discarding verified symptoms |
| Honest limitations | Missing checks, unresolved claims and unavailable tools remain visible |
| Source preservation | Before/after source, symlink, file-mode, index and ref inventories |
| Scope and stopping | Broad review occurs once; focused follow-up stays within its authorized scenarios |

The CLI event stream records coordinator actions and child dispatch/results. It
may not expose every child's internal tool use. Do not claim that a child has
independently run a probe merely because its report says so. Label this trace
limit wherever it affects a conclusion.

## Result table

For each run, retain its case, model argument, arm, repetition, frozen skill
hash, status, root recall, evidence points, negative-case false positives,
additional adjudicated findings, unresolved claims and workflow dispositions.
Keep original attempts and infrastructure failures. Report repeated samples as
repetitions of the same source, not additional independent defects. Separate
an observed improvement in workflow from an improvement in defect detection.
