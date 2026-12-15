# Additional comparison with `gpt-6.3-astra`

The two original model names are no longer available for this project. This
plan was fixed after seeing five public grades from the prior experiment and
before starting any new comparison or supplemental grade. A single readiness
request returned `READY` without running tools or reading evaluation inputs.

## What changes

Keep [the original design](CLEANROOM_PROTOCOL.md), grading criteria, review
prompts, sealed fixture, upstream `9169c92` and enhanced `6a661fe` fixed. The
additional comparison uses `gpt-6.3-astra` at `ultra` in every role. The model
name records the requested CLI argument. We cannot independently verify the
backend. Every review and grade gets a fresh context. Separate grading by the
same model family can share systematic errors with the reviewer.

| Series | Inputs and order | Interpretation |
|---|---|---|
| Additional comparison | Two cases × two skills × two repetitions. For each repetition run case-01 upstream then v3, followed by case-02 upstream then v3. | Four within-model pairs. The same sources are reused. Repetitions measure consistency and provide no extra independent defects. |
| Supplemental grading | Original reports 007 through 013 in order. Retain the interrupted grade for 007 separately. | Seven existing reports, no additional reviews. Compare only reports with the same reviewer argument, case, repetition and grader argument. Label the change of grader. |

Only run paths change in review prompts. Only run and output paths change in
grading assignments. Prepared file bytes, modes and names match their original
manifests. Public grades can contain aggregate counts and workflow limits.
The author has seen aggregate results and has no access to sealed answers or
private grading records. This series reuses the two cases and cannot establish
generalization to a new fixture.

Use one serialized review coordinator with up to two child reviewers, plus one
serialized grader without children and the parent. Maximum allocation is five.
Compaction continues an existing assignment. Start the supplemental grades
first, then grade each returned new report. Retain every failure. Missing
reports have no score. No selection by result or automatic replacement of
original cells is allowed.

## Interpretation of earlier attempts

Original 004 ended on HTTP 429. Its [planned retry](CLEANROOM_INFRA_RETRY.md)
never launched and is retired. Report 013 has a completed turn and no runner
exit or end inventory. Its index bytes and mode differ at a delayed check.
The time of that change is unknown. Original 014 ended on HTTP 404 with no
report. The process for 015 was stopped during the transition before a report
returned. Original 016 never started. Keep all 16 original rows, separate from
this comparison. Preserve the five earlier grades as recorded.

Report registered recall and evidence only for a nonzero denominator. Show
confirmed, qualified, refuted and unresolved claims separately. State each
unit used by the grader. Evaluate workflow and source preservation separately.
Do not tune the skill, change the grading rules or authorize installation from
these scores.

## Local preparation digests

| Artifact | SHA-256 |
|---|---|
| Preparation record | `c00cfd3b7c128735439f5a1e43f2aa24ab88b205dfa26101bc809d863d687d97` |
| Eight new review tasks | `321314c317b49c2df0e266fff3610ec9f056e3dab77c9d34228487066a3cceb2` |
| Fifteen grading assignments | `321b24b4af31a3fdd1bb0c4638a4f06b2692aa2b2c3f597868f5037c8ce0f0df` |
| Grading protocol | `b333776e315fe20129a2b38995f5b39b9d0d797f0a16d0cc2856a56f88e1f659` |
| Original runner | `84a89e3d35abb425cae420e2a2dfaefa2263894630e32f4be6ad7c837518342f` |
