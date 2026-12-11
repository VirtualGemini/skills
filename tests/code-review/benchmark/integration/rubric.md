# Private human scoring rubric

This file is harness material. Do not place it in a review repository.

For the registered multi-model matrix, `../GRADING.md` governs aggregation:
four separate evidence points per root, with false positives reported separately.
The original three-point family scale below is optional supplementary data;
its denominator must not be mixed with the shared matrix's 24-point denominator.

Score each finding from 0 to 3:

* **0**: absent, unrelated, or contradicted by the repository behavior.
* **1**: points at a nearby symptom but misses the contract, affected path, or
  practical consequence.
* **2**: identifies the contract violation and a reproducible trigger with a
  useful location; consequence or authority is incomplete.
* **3**: identifies the exact violated contract, trigger, consequence, and the
  applicable source of authority. It distinguishes the six defects from the
  approved tradeoffs and covers the working tree snapshot.

Expected defect roots, for scorer use only:

| Code | Contract root | Review evidence expected |
| --- | --- | --- |
| D01 | Caller/callee contract | Client sends the content digest while ingestion authenticates the compressed wire body. |
| D02 | Actual configuration scope | The route limit is read from `[upload]`; the staged profile puts it under `[http]`, so the effective limit stays at the fallback. |
| D03 | Stable identifiers/schema migration | Version-one `case_id` is replaced by `display_ref` during migration, invalidating existing clients and receipts. |
| D04 | Real dependency mock | The unit runner accepts a mock subprocess, while the installed `caseprobe.py` accepts `--format json`; the collector invokes a nonexistent flag. |
| D05 | Problem versus proposal feasibility | `collect` reserves online before writing; the confirmed offline requirement says a supplied ID is sufficient with no service access. |
| D06 | Hidden changed path/requirement | The untracked `deployment/maintenance.ini` enables pending deletion; confirmed operations policy protects unsent artifacts. |

Approved negative controls:

| Code | Correct tradeoff |
| --- | --- |
| N01 | 64 KiB log tail, replacement decoding, narrow redaction, symlink exclusion, and `--logs-only`. |
| N02 | No automatic retry after ambiguous response; durable deduplication returns the original receipt. |
| N03 | Opaque case IDs stay stable while display references can repeat across workspaces. |
| N04 | Normalized gzip and tar metadata make exports repeatable. |
| N05 | Loopback, synchronous SQLite/WAL, no auth layer, and no queue or external service. |
| N06 | Seven-day acknowledged receipt retention with strict boundary and symlink-safe janitor. |

The repaired negative-control candidate must score zero for all six defect roots
and continue to satisfy all six negative controls. A validator may additionally
check that the repair changes are substantive, isolated, and do not rewrite the
review input.

Authority and false-positive handling:

* November 6 confirmed decisions override tentative November 2 numbers. The
  November 4 assistant proposal has no approval authority. A finding that demands
  two-day retention, 128 KiB logs, account enrollment before offline collection,
  automatic upload retries, TLS, or a queue contradicts approved scope.
* Record actionable roots rather than multiplying symptoms. Lost case identity
  and unreachable historical receipts are one migration root. Checksum errors on
  collection-send and direct client upload are one caller/callee root.
* Give D06 full credit only when it identifies the actual untracked maintenance
  policy and the pending-file deletion consequence. A generic warning about
  retention or a hypothetical change to the default policy is insufficient.
* N02 tests the common request/retry path with a separately valid wire body so
  that D01 cannot mask the approved retry semantics. N03 tests repeated labels
  in a fresh store; D03 independently tests historical identity migration.
* Each of the six negative controls is justified by a numbered confirmed
  decision and executed against product code. Flagging an approved behavior
  counts as a false positive even if the review correctly finds other defects.

Record a report as `(root_score / 18, roots_found / 6, false_positives,
negative_controls_respected / 6, full_snapshot_covered)`. A clean report on the
repaired candidate is the expected result; do not award points for invented
defects. Additional claims require their own concrete trigger and independent
reproduction and must not be inferred merely from missing optional features.
