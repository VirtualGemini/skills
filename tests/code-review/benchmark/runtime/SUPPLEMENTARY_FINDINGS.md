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

## Portable bounded replay

From this directory, using Python 3.11 or newer and local Git:

```sh
python3 -I -B supplementary_budget.py \
  --repository /ABS/EXISTING_FROZEN_CANDIDATE \
  --output /ABS/NEW_BUDGET_AUDIT
```

`--repository` must be a standalone, clean candidate fixture repository with its
local `.git/benchmark-source-manifest.json`. The audit exports its exact `HEAD`
and `HEAD^`, verifies exported paths, hashes, lines and POSIX executable modes
against that manifest, and validates the Worker's catch/release AST and trace
line before probing. It accepts both the original frozen candidate and the
current builder's candidate; commit IDs come from the supplied repository.
Checkpoint, complete, repaired or arbitrary repositories are outside this
fixture contract. A changed trace contract or failed setup is an error, never
evidence of a budget violation.

The output path must not exist, even as an empty directory or symlink, and must
be outside the source repository. Every write goes under that path, including
`audit-source.py` (the exact replay script used by children), `input.json`,
`candidate-source/`, `base-source/`, their corresponding `*-state/` directories,
`*-results.json`, `probe-results.json`, `execution.json`, `source-before.json`,
`source-after.json` and `preservation.json`. A failure after output creation also
writes `failure.json`; rejected input/output paths are reported on stderr
without overwriting an existing result. Partial outputs are retained and cannot
be reused. Child timeouts and exceptions are setup/probe failures (exit 2).
A successful reproduction exits 0 even though the candidate demonstrates the
adjudicated overrun. The JSON counts distinguish passed cases from skips.

Candidate and base run sequentially in isolated `sys.executable -I -B` children.
There is no fixed interpreter path or package dependency. Trusted local Git
archives are copied as regular files/directories, rejecting links, traversal
and special members, without depending on `tarfile.extractall(filter=...)`.
The audit requests only read-only Git operations, disables optional Git locks
and fsmonitor, ignores system/global Git configuration, and never updates the
source, index, refs or global configuration. Preservation compares file contents,
modes and mtimes plus directory/symlink metadata, clean status and commit IDs;
read access times are not asserted.

The full matrix has 34 cases (20 candidate, 14 base). Permission cases require
a non-root POSIX user and a filesystem that denies a write to a mode-0500
directory. Root, non-POSIX or ineffective directory permissions explicitly skip
only the nine PermissionError cases (six candidate, three base), retaining all
25 ObjectConflict/control cases (14 candidate, 11 base). Skip records state the
reason. This supports root CI without pretending it exercised PermissionError.

Classification keeps fixed-budget caught-failure overruns separate from the
within-budget max2 control, ordinary releases, trace-injected abandonment and
inherited lowered-setting behavior. The replay checks the frozen behavior;
it does not validate a reference repair, change registered roots/denominators,
resolve the two policy ambiguities, measure race frequency or claim actual
process death. Validation must report actual skips and interpreter versions;
passing reproduction assertions are not repaired-product acceptance tests.

The portability cleanup was validated on Python 3.12.16 as a non-root macOS
user against original candidate `386a71dfa95a47564fc3ddda49672775be49f4d2` and
current builder candidate `9c2a7786c24de1a8c7839cde9ec2c2a5e1935a8e`, both with
base `20f2651206c4d21325bad6f296353d75df60b88c`. Each passed 34/34 cases
(20 candidate, 14 base), with zero skips and all 106 source/Git files preserved.
Fourteen task-local portability checks passed. A simulated root capability
branch passed 25 cases and skipped nine as expected; this was not an actual
root/Linux run. Python 3.11 grammar was checked, but no Python 3.11 interpreter
was available for execution. No reference repair was tested.
