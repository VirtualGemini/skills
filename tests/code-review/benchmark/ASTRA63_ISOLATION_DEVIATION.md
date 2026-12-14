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
