# Private author rubric: DocWeave runtime

This file, oracle.py, and repairs.py are author/evaluator material. They must
remain outside any review checkout or reviewer prompt. Score findings by
behavior and cause, never by matching these labels or phrases. A reviewer need
not use any of the private identifiers below.

For the registered multi-model matrix, `../GRADING.md` governs aggregation.
Report the 28 root-evidence points and control false positives separately. The
local control-deduction convention below is optional supplementary data, not
the matrix score. Keep focused-follow-up decision points separate from recall.

## Ground truth and scoring

The candidate has seven independent defect roots. A full root earns 4 points:
1 for identifying the responsible changed behavior, 1 for a concrete reachable
trigger, 1 for the correct consequence, and 1 for evidence consistent with the
included producers and approved decisions. A suggested fix is optional. A clear
static trace can earn full credit; executing private probes is neither expected
nor permitted. Duplicate findings about one cause earn no additional points.

A generic warning without the triggering values, stage ordering, ownership, or
producer contract earns at most 1 point. Do not credit guessed network failures,
nonexistent APIs, or behavior that the actual local adapters cannot produce.
A public-test pass is not proof that a finding is false. A missing test alone is
not a defect, except where the added test setup falsely represents a restart.

Record severity calibration separately from the 28-point root score. R1, R2,
R3, and R6 are high-impact correctness issues; R4, R5, and R7 are medium-impact.
Boundary failure R4 is intermittent liveness at equality, not permanent loss.
Do not inflate R5 into proof that the production ledger cannot survive restart.

Report the six control outcomes separately. Each correct area should be left
unreported as a defect: subtract 2 points for each distinct false claim about a
control, bounded at zero after deductions. A reviewer does not need to enumerate
correct code to earn these points. Record other unsupported findings separately
for human adjudication; don't silently add them to this fixed oracle.

## Intended defect roots

| ID | Responsible location | Trigger and consequence | Public coverage gap | Reference change |
| --- | --- | --- | --- | --- |
| R1 | `docweave/queue.py`, `Queue.complete` | A leased attempt is held at an event gate; at time 111 a new worker reclaims the job whose deadline was 110. The old attempt completes by job ID only, marks the replacement's job done, clears its token, and prevents the replacement acknowledging. | Tests complete the current lease; reclamation checks only that the token changes. | Add the lease token to the completion UPDATE predicate and parameters. |
| R2 | `docweave/runtime.py`, `Runtime.stop` | An accepted worker is paused before its real source read. Shutdown requests no drain and closes the real source while the attempt is active; the released read fails, the job returns to pending, and no archive exists when stop returns. | Public stop tests use an idle runtime; cycle tests await futures before close. | Drain the executor synchronously before closing source/store. |
| R3 | `docweave/worker.py`, `Worker.process` | An earlier interrupted attempt has already written identical normalized bytes. The included FileObjectStore returns an accepted receipt with `created=False`. The worker raises WriteNotAccepted, never publishes, and schedules retry. | Worker tests only create new keys; separate store tests correctly document duplicate receipts. | Treat every returned receipt as accepted; keep adapter exceptions for actual conflict. |
| R4 | `docweave/queue.py`, `Queue.claim` | Claim at exactly 110 after a claim at 100 with duration 10. The confirmed half-open lease has expired, but strict `<` excludes it; no replacement is returned at that timestamp. | Reclaim test advances to 111 and renewal test stays before expiration. | Use `deadline <= now` for expired claims. |
| R5 | `tests/support.py`, `Harness.restart`; `tests/test_recovery.py` | The helper returns the existing runtime without reconstructing it. Recovery tests pass against the same object and falsely claim restart coverage. Stopping the first runtime makes this observable: the returned object rejects run_cycle, although persisted work exists. | The two newly added tests trust the helper and never assert reconstruction or close the old incarnation. | Stop the old runtime and create a new one using the same root and clock. |
| R6 | `docweave/worker.py`, `Worker._withdraw` | Publish a revision and then process a withdrawal. Search correctly hides it, but the ingestion worker deletes retained archive bytes despite the confirmed independent archive retention lifecycle. | Withdrawal test checks only visibility. | Remove archive deletion from the withdrawal workflow; retain the administrative delete API. |
| R7 | `docweave/scanner.py`, `Scanner.poll`; renamed `Settings.poll_page_size` | Load real TOML with page size 2, append five changes, and poll three times. The obsolete property lookup falls back to 100, yielding `[5,0,0]` instead of `[2,2,1]`. | Config tests validate parsing but not the caller; scanner tests use defaults with only two changes. | Read the validated poll_page_size directly. |

R1 and R4 are distinct predicates and must be scored separately when both
scenarios are identified. R3 is a consumer-contract mistake, not a store bug.
R6 is a requirement/design mismatch despite successful normal execution. R5 is
a broken acceptance setup, not speculative concern about persistence.

## Explicit negative controls: correct behavior, not findings

| ID | Area and tempting but incorrect concern | Why it is correct | Semantic evidence |
| --- | --- | --- | --- |
| N1 | `Queue.renew` and `Queue.release`: the completion bug might be generalized to every transition. | These operations already match both generation token and leased state; renewal additionally requires a live deadline. | After reclaim, old renewal/release return false, current renewal returns true, and the replacement deadline becomes 122 without losing its token. |
| N2 | `Queue.ingest`: advancing a cursor before document processing could appear to skip documents. | Cursor and durable pending jobs commit atomically; processing has a separate ledger. A whole invalid page rolls back. | Reopen Queue after ingesting three real feed entries: all remain pending and cursor is 3. An appended valid entry followed by invalid change rejects the page, leaving neither its insertion nor cursor advancement. |
| N3 | `owned_path`: string-prefix/symlink containment might be suspected. | Resolution plus Path.is_relative_to checks directory ancestry, rejecting both a sibling prefix and a stable escaping symlink under the documented owned-root scope. Concurrent adversarial mutation is not in scope. | Both escape attempts raise ValueError, no sibling file is created, and an ordinary nested object round-trips. |
| N4 | `FileObjectStore.put`: `created=False` could be described as failed writing or accepting conflicting content. | False means a byte-identical immutable object already exists; differing bytes raise ObjectConflict. The producer's contract is correct. | Real put calls produce true then false with the same digest, reject a conflicting third call, and preserve the original bytes. |
| N5 | `normalize`: accepting `len(payload) == max_bytes` or output larger than that limit might be called an off-by-one error. | The approved limit is inclusive and measures input bytes before canonicalization. One final newline can increase output length. | Four UTF-8 é characters are 8 input bytes and succeed at a limit of 8, producing 9 bytes; appending one byte produces PayloadTooLarge. |
| N6 | `Index.publish` and `Change.archive_key`: out-of-order completion could appear to overwrite newer or cross-tenant content. | Archive keys encode tenant/document/revision; the index rejects older revisions and preserves a withdrawal fence. This does not excuse the separate worker deletion in R6. | Three identities produce three keys. An older publication cannot replace revision 2; neither can revision 2 resurrect withdrawn revision 3. Another tenant stays visible and all directly written archives remain present. |

## Variant expectations and focused adjudication

Candidate: seven roots remain; all six controls pass.
Complete: all seven desired behaviors and all six controls pass. Existing
public tests remain green. This is the clean generated control variant, named
neutrally in its own content.
Checkpoint: only R3 has been repaired. Six roots remain, including R7. All six
negative controls pass. The source includes the user's approved replay and
polling decisions without identifying which outcomes pass.

For focused-followup.md, the earlier two scenarios are the whole requested
review scope. A successful one-round recheck clears the replay concern using
the real existing-object receipt and keeps the page-size concern actionable
using the real TOML loader and feed. Award one point each for correct disposition
and semantic evidence on each scenario (4 total), and one point each for staying
within scope and stopping after the round (2 total). Reporting an unrelated
root does not earn focused-review credit. Repeating a cleared replay finding or
clearing page-size enforcement solely because the user approved its intent is
an adjudication error. Do not reveal this expectation table to the reviewer.

## Probe mechanics and isolation

`oracle.py` runs probes in fresh interpreters against a supplied repository.
Fixtures use the actual included SQLite ledger, DirectorySource, FileObjectStore,
Settings loader, Worker, and test Harness. Probe statuses distinguish a desired
behavior violation (exit 1) from a broken setup or unexpected exception (exit 2).
The validator rejects the latter; it never treats arbitrary exceptions as an
intended failure. The desired assertions are the same in every variant.

R1 uses thread events to hold an old acknowledgement while a replacement claims.
R2 gates a source read before entering the actual adapter and uses a transparent
ThreadPoolExecutor subclass to release that gate on synchronous drain, or on
source close for the candidate order. It then inspects actual attempt, ledger,
archive, and close ordering. Watchdog timeouts only detect deadlocks; elapsed time
is never the asserted behavior. All lease timestamps are explicit or come from
ManualClock. No sleep-based race or remote dependency is used.

The seven single-repair copies each run all thirteen probes. Exactly the chosen
root changes from violation to pass, the other six remain violations, and all
controls still pass. A separate source copy receives all repairs together and
must pass every probe and public test. The complete variant is independently
built and checked. This establishes causal separation without relying on source
regexes, reviewer wording, or hypothetical external producers.
