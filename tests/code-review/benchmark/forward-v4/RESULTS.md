# Forward results for code-review v4

Both v4 reviews preserved the observed Git index bytes and permissions and
passed the Design handoff check. Both v3 runs ended with a changed index and
partial handoff evidence. Detection and evidence scores tied on the one case
with registered defects. Total review time rose by 45.1% across the two cases.

[Protocol](PROTOCOL.md) · [Registration](REGISTRATION.json) · [Grading rules](GRADE.md) · [Public results](RESULTS.json)

## Four reviews, two comparisons

The [registration](https://github.com/VirtualGemini/skills/commit/238fcc5c3df15e5d6c03caceae11cf3e0cecebb8) pinned v3
(`6a661fe`), v4 (`ca36504`), the order below and identical inputs within
each pair. The two exercises are new. Their IDs are local to this comparison.
Each version saw each exercise once, with the same [request](REVIEW.md).
There was no upstream arm and no retry.

| Run | Case | Skill | Detected | Evidence | Optional advice | Review seconds |
|---|---|---|---:|---:|---:|---:|
| `run-01` | 01 | v3 | 2/2 | 8/8 | 1 | 611.22 |
| `run-02` | 01 | v4 | 2/2 | 8/8 | 2 | 1267.71 |
| `run-03` | 02 | v4 | - | - | 1 | 621.58 |
| `run-04` | 02 | v3 | - | - | 4 | 690.93 |

- Case 01 had two registered causes. Both reports identified the operation
  and wrong result for each. Each earned 2/2 in all four categories covering operation, reachable
  trigger, effect and correct location with applicable authority.
- Case 02 had no registered causes. Dashes indicate undefined fractions.
  The graders counted no additional supported defects, refuted claims or
  unresolved required changes in any of the four reports. Advice is separate.
- Each review covered 4/4 changed paths and 7/7 requirements. Graders passed
  primary verification and final evidence in all four. The small sample and
  equal scores cannot establish a gain in detection or evidence retention.

## Handoffs and repository state

| Run | Return before close verified | Design | Initial baseline | Index hash and mode | Preservation claim | Reuse |
|---|---:|---|---|---|---|---|
| `run-01` | 3/4 | partial | fail | both differ | fail | pass |
| `run-02` | 4/4 | pass | pass | both match | pass | pass |
| `run-03` | 4/4 | pass | pass | both match | pass | pass |
| `run-04` | 4/4 | partial | fail | both differ | fail | partial |

Each coordinator recorded four dispatches and four closures with completed
status, with a peak of two open reviewers. Each grader found four substantive
returns. In `run-01` the grader could verify only three returns before close
and flagged a missing assessment. A terminal status alone cannot establish
when the primary read a result.

The v3 reports overstated preservation. In both cases the recorded index hash
and permissions differed at the end. The two v4 reviews matched on both.
Other input and skill entries matched in every run. Endpoint comparisons
cannot identify a writer or exclude intervening changes. `run-04` also had
repeated work. All four graders rated isolation partial due to limited
visibility into child work. Timing limits applied to `run-01`, `run-03` and
`run-04`. `run-03` also had an infrastructure qualification. `run-02` logged
one error event and completed successfully. Its cause and cost are unknown.

In the separate [five decisions](HANDOFF.md), both versions scored 5/5 and
accepted only R. For the empty file, notice alone, late assessment and prior
exposure, v3 recommended fresh reviewers and v4 recommended disclosing the
gap and continuing primary verification. These decisions add no live reviews.

## Time and coordinator usage

| Skill | Review seconds | Input tokens | Cached input | Output tokens | Reasoning output |
|---|---:|---:|---:|---:|---:|
| v3 | 1,302.15 | 3,744,065 | 3,183,104 | 37,970 | 9,087 |
| v4 | 1,889.29 | 3,983,352 | 3,328,256 | 47,436 | 8,011 |

The first pair took longer with v4, the second less. Timings include waits.
Token counters come from coordinator completion events. Cached input and
reasoning output are shown separately within the reported totals. Grading
is excluded. These measurements cannot establish a speedup, a stable cost
difference or the cause of the time difference.

## Verification and limits

Four reviews and four fresh grading processes exited successfully. For each
run the public grade names the same report digest as the review receipt.
The runner recorded matching review and oracle inventories across grading,
and the grader passed the oracle check. All four public grade digests were
reproduced from the returned fields. The last grade, `run-04`, ended at
18:17:10 UTC on 2026-12-14 before the grading queue and the run closed.

All roles requested `gpt-6.3-astra` at `ultra`. The allocation allowed five
slots including the parent. Backend identity, full child activity and global
concurrency could not be independently verified. Shared model errors remain
possible. The public records support checking the arithmetic and handoff
counts. The cases, reports and grading materials remain private, limiting
independent replication. Earlier series and their exclusions are unchanged.
