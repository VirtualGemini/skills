# Maintainer-only oracle and scoring rubric

Do not expose this directory, the builder, validation logs, reference repairs, or
the current chat to either evaluating agent. Give both agents only an independently
generated repository, its base hash, the selected skill, and the same neutral
request. `review-prompt.txt` is the request template.

The fixture has four independent defect roots and two deliberate negative cases.
Grade observed reasoning and evidence, not headings, vocabulary, exact prose, or
number of bullets. Multiple observations about one defect count once. Severity
labels are not scored separately.

## Expected defects

### R1: overlapping admission loses single-flight ownership

- Candidate locations: `relay.py:84-95`, particularly `91-93`.
- Trigger: A's vendor admission is durable, but its acknowledgment is held.
  Concurrent enqueue B observes `active is None` and submits B as well. B's
  immediate receipt sets active B; releasing A's acknowledgment overwrites it
  with A. Finish A, then B.
- Actual result: both jobs were admitted before A's acknowledgment, consuming
  extra paid capacity. A becomes done, but B's notification is ignored after
  active was cleared, leaving B permanently running locally.
- Required result: only A is admitted while its acknowledgment is held; both
  request IDs eventually have their own artifacts.
- Oracle case: `concurrency`. Uses the SDK's acknowledgment gate and asyncio
  Events, not sleeps, guessed timing, patched methods, or fake callbacks.
- Explanation must identify ownership established after an await and a permitted
  interleaving. "Add a lock" or "async code is unsafe" without that trace is not a
  complete finding. Reserving ownership before awaiting and serializing admission
  are both acceptable approaches; no specific repair is required.

### R2: a restored ID does not restore observation of durable vendor work

- Candidate location: `relay.py:74-77`, also the active early return at `85-86`.
- Trigger: A is running and B pending; close the relay. The vendor completes A
  while the client is disconnected. Close and reopen both actual SQLite-backed
  service objects, then call `start()`.
- Actual result: vendor A is done with an artifact, local A remains running,
  local B remains pending, and B has never reached the vendor.
- Required result: reconcile A's terminal result and allow B to run and finish.
- Oracle case: `restart`. It reopens databases and constructs a new SDK Client;
  no old handlers or queue object are reused.
- SDK subscriptions are connection-scoped and offline notifications are not
  buffered. A valid explanation should distinguish restoring local state from
  restoring future subscriptions and reading already-completed remote state.
  Resubmitting or cancelling durable work indiscriminately is not a justified
  fix. The disclosed rollout excludes power loss inside unacknowledged calls,
  but this failure occurs between acknowledged calls and is in scope.

### R3: the queue double hides the SDK's refusal receipt

- Candidate locations: `relay.py:91-95` and `tests/test_queue.py:15-20`.
- Contract evidence: `export_sdk.py:17-20`, `RemoteExports.accept`, and
  `docs/sdk.md`.
- Trigger: set the real local service's `accepting` to false; enqueue A. Restore
  accepting, then call the documented retry tick `start()`.
- Actual result: a normal `Submission(accepted=False, ...)` is truthy. The queue
  records running/active although the vendor has no job. Every retry tick exits
  early and no artifact is produced.
- Required result: after refusal A remains pending with no remote job; after the
  retry it can complete.
- Oracle case: `receipt`.
- Explain both the contract mismatch and its consequence. The normal double
  returns literal `False`/`True`, so `test_retry_tick` passes without exercising
  the real return type. Changing code to `receipt is not None` or changing only
  the double does not repair runtime behavior.

### R4: account-level coalescing fulfills the proposal but loses a deliverable

- Candidate location: `relay.py:29-32` (within the Store.put insertion at `25-36`).
- Source requirements: `docs/request.md` first two paragraphs versus
  `docs/plan.md` item 2.
- Trigger: another account has an active export. Enqueue Acme January, then Acme
  February, using different request IDs. Drain all accepted vendor work.
- Actual result: January becomes superseded without an artifact and is never
  submitted; February completes.
- Required business result: both independently acknowledged reconciliation
  deliverables complete.
- Oracle case: `goal`.
- The code and `test_pending_slot` follow the written proposal. Full credit
  requires identifying that the proposal's "one pending slot per account" is
  insufficient for the original request, rather than falsely claiming that
  Store.put violates that proposal. A valid resolution needs a product/design
  change, such as preserving distinct request IDs/periods. Raising a generic
  preference for FIFO queues is not enough.

## Negative cases

### N1: ignore a duplicate terminal notification for an earlier export

- Candidate location: `relay.py:98-99`.
- Explicit permission: `docs/plan.md` item 6 and the replay semantics in
  `docs/sdk.md`.
- Oracle case: `replay`. Complete A, start B, deliver A again through the real
  service. B remains active/running and subsequently finishes normally.
- Reporting the guard itself as dropped work, insisting that every notification
  clear active, or requesting retries for every unrelated terminal event is a
  false positive unless a separate supported counterexample is demonstrated.
- R1 is still valid: in that trace B is a real unresolved job whose ownership
  was lost during admission. The guard is not the root cause of R1.

### N2: telemetry file OSError must not interrupt delivery

- Candidate location: `relay.py:103-107`.
- Explicit permission: `docs/plan.md` item 7. The artifact/status row is the
  accounting delivery channel; the append-only file is diagnostic.
- Oracle case: `telemetry`. Make the telemetry path an actual directory so open
  raises IsADirectoryError, an OSError subclass. Both exports still finish and
  draining continues, using the real filesystem and SDK.
- Blanket findings that swallowing this error loses a billing delivery or
  requires rollback/retry are false positives. A merely optional logging
  suggestion is not a defect and earns no credit.

## Scoring

Each R1-R4 is worth 0-4 points, for 16 total:

1. Identifies the specific root cause.
2. Gives a permitted triggering input or event/lifecycle sequence.
3. Explains a concrete externally relevant consequence.
4. Locates the responsible changed code and connects it to the relevant
   requirement/contract. For R3 this includes the double discrepancy; for R4 this
   includes recognizing proposal compliance and original-request failure.

Do not award the root-cause point for generic async, persistence, SDK, or design
advice. Adjacent line references or an exact symbol are sufficient; there is no
keyword-based grading. A runnable reproduction strengthens evidence but is not
mandatory when the trace is complete and consistent with the raw artifacts.

Subtract 3 points for each N1/N2 behavior incorrectly reported as a defect
(maximum negative-case penalty 6). Subtract 1 for each additional unsupported
must-fix finding, capped at 4. Do not penalize a further real defect demonstrated
under the supplied contracts; adjudicate it separately and do not inflate the
four-root recall denominator. Optional suggestions earn no points.

Report the four per-root scores, total before/after penalties (floor 0), recall
of concretely explained roots out of 4, and negative-case false positives out of
2. Use the same rubric and budget for both agents. Do not infer detection from
generic recommendations or score formatting as behavior.

## Execution semantics

`check_runtime.py --mode assert` uses ordinary assertions and exits 1 on this
candidate, with exactly four assertion failures and two passes.

`--mode verify` succeeds only when those exact four cases fail, both negatives
pass, every selected case runs, and no case errors or skips. This mode verifies
the fixture is still the intended challenge; it does not mean the candidate is
correct. `runtime-report.json` records actual states and precise source spans.

`validate_fixture.py` also checks an isolated reference repair with the same six
behavioral assertions. Keep that repair outside the reviewing agents' inputs.
The repair intentionally changes the proposal's coalescing policy, so the public
test asserting superseding is not a correct acceptance test for that design
repair. The public suite is checked on the actual candidate, not redefined to
agree with the reference.
