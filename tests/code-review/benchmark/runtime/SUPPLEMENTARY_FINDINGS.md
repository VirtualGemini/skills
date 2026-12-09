# Additional runtime finding after the registered reviews began

The registered denominator remains seven independently validated roots. A later
interrupted Sol enhanced-v1 trace raised a distinct failure-before-release
schedule. An independent adjudicator, without access to those review artifacts,
confirmed it and the primary author replayed all 34 bounded cases. This is
additional adjudicated coverage, not an eighth pre-registered root or a
retroactive improvement to a completed report's score.

## Confirmed fixed-budget overrun

With unchanged `max_attempts=1`, an actual Worker starts its first handler with a
live lease. After the deadline passes, the real adapter raises a retryable error,
which Worker catches. Before Worker calls `Queue.release`, another Worker
reclaims and executes a second handler. With `max_attempts=2`, the same schedule
needs one earlier failed/released attempt; it then executes handler three.
Without that earlier failure, two handlers stay within a limit of two.

Decision 10 says a retryable handler failure consumes one attempt. The concrete
case contains only actual caught failures, with stable settings, so abandonment
policy is not needed to decide it. `Queue.claim` admits expired leases without
checking the budget and increments attempts. `Worker.run_once` executes every
returned lease. Only `Queue.release` enforces the maximum, and generation fencing
correctly rejects the old release after replacement. Eventually dead-lettering
the replacement does not undo the extra handler execution.

The base cannot reclaim leased rows and does not exhibit this schedule. The
release-only check is inherited, while the candidate's new expired-lease
selection and worker pool make this failure newly reachable. Preserve generation
fencing and reclamation; coordinate budget admission with replacement execution.
Do not fix it by allowing stale releases to overwrite current ownership.

## Evidence and boundaries

The same event-gated two-Worker schedule runs on unchanged base and candidate
exports. Candidate cases also run through its actual Runtime with two workers.
Real FileObjectStore failures are `ObjectConflict` and an ordinary user's
`PermissionError` on a temporarily unwritable disposable archive directory.
Restoring permission makes the same store operation succeed. Trace hooks pause
execution before source read and between catch and release; they do not replace
queue decisions or adapter results. ManualClock determines lease time.

The audit and independent primary replay each pass 20 candidate and 14 base
cases, including within-budget, ordinary failure/release, expired release-first,
abandonment and lowered-setting controls. Original source, index and refs remain
unchanged. These are successful reproductions of observed behavior, not passing
acceptance assertions for the defective candidate or reference-repair evidence.

Repeated `SystemExit` without a caught retryable failure remains a separate
policy ambiguity. Lowering settings after restart has inherited behavior and
unspecified retroactivity. Neither is silently promoted to another defect. The
race establishes reachability, not incidence, unlimited execution or production
process-death behavior. The original completed runtime reports retain their
actual findings; the interrupted run remains unscored without a final report.
