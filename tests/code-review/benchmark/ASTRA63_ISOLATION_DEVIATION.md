# Astra 6.3 Grader Isolation Deviation

Date: 2026-12-14

The parent process accessed event-type/count metadata from the protected log
for supplemental grade `legacy-007`, beyond the public-only boundary. No event
bodies, grader judgments, review findings, report text, source fragments, or
semantic score were read or used.

The entire attempt is quarantined, including any public-grade outputs. They
must not be inspected, scored, summarized, or included in aggregate results.
The original job record is preserved unchanged; the frozen assignment and
other jobs are unchanged. The public aggregation tools mark this job as
quarantined without reading its status or grade outputs. Remaining jobs
continue under the original public-only boundary.

## Scope qualifications for `legacy-010`

During handoff the parent attempted to list the grader directory for
`legacy-010` and the old review directory for `eval-008`. Both commands used
an unsupported `find -printf` expression on macOS. They produced no listing.
A reproduction in an unrelated temporary directory confirmed that the local
parser rejects this expression before traversal. The result below relies on
public status and the two public aggregate files after successful return.

The grader separately disclosed a listing beyond its assigned scope and a
hash check of a referenced registration file outside it. It reported leaving
the shared matrix unopened and using no other review or grade. An initial
Git status check lacked an explicit optional-lock setting. Read-only helpers
ran on original records and an initial wrapper lost its exit status. Reruns
on isolated copies agreed. The source and skill checkpoints preceded tests,
but the broader run checkpoint came later. No endpoint mutation was observed.
The grader trace remains private.

Retain this comparison with these limits. Neither the verified task hashes
nor the reruns certify strict isolation. The exclusion of `legacy-007` stands.

## Later parent access during queue diagnosis

The parent printed a top-level queue summary that included status metadata
for the quarantined job. This bypassed the exclusion in the per-job status
reader. The parent also used a two-level filename search at the series root.
The search returned only top-level execution metadata, but it traversed
container directories outside the fixed-file allowlist. Neither operation
opened a grader log, a review report or an individual grade. No quarantined
status, score or finding contributes to the results. Further reconciliation
uses the fixed reader, which excludes this job before opening any job file.

## Interrupted grading of `new-002`

The original grading launcher was no longer present. No matching grader
process was visible and the launcher left no queue-end receipt. The last
public status of `new-002` still says `running`. The completed turn there
belongs to the review. Its grader has no recorded exit, end time or inventory
comparison. The cause of the interruption is unknown. The parent left the
original status unchanged, did not inspect any grade for that job and
excluded it from scoring and retries.

A separate local continuation started at 19:46 on 2026-12-14 (UTC+8).
It verified the frozen assignments and ran only the untouched suffix,
`new-003` through `new-008`, in order, using the original grading function.
The continuation records its own completion and keeps the original missing
receipt visible. This separate record is the prerequisite for evaluating
the previously registered [retry conditions](ASTRA63_RETRY.md). The public
receipt records the continuation code and receipt digests. No extra review
slot or additional score for `new-002` is authorized by this recovery.
