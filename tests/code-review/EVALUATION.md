# Evaluation record, 2026-12-08

## v4 comparison, 2026-12-14 UTC

The [forward results](benchmark/forward-v4/RESULTS.md) compare `6a661fe` and
`ca36504` on two fresh exercises. All four reviews and independent grades
returned successfully. Both versions scored 2/2 for detection and 8/8 for
evidence on the first exercise. The other had no registered defects.
Only v4 passed both Design handoffs and preserved index bytes and permissions
on both exercises. Total review time increased by 45.1% in this sample.
All graders reported limited child visibility. Each version ran once per case.

The [deterministic suite](README.md) passed 70/70 on Python 3.12.16 and the
snapshot subset passed 45/45 on Python 3.9.6. Both versions correctly judged
all five supplied handoff records. The historical counts, case names and
stage-specific statements below belong to the earlier series.

## Earlier evaluations

The [original series](#original-model-series-at-the-model-transition) and
[Astra 6.3 comparison](#astra-63-comparison) use the same two cases.
The [execution table](#execution-status-and-reproducibility) includes failures.
The first paired trial below describes `1bcbe37`.

This is a downstream enhancement of `code-review` only. The original installed
plugin was not replaced, and no other skill's instructions were changed.
Supporting docs, tests, a dedicated CI workflow and a patch changeset belong to
this change. Upstream `ask-matt`, `implement` and `implement-spec` remain unchanged;
this does not fix their independent routing or repair-loop policies.

## Motivation and boundaries

| Source | Concrete response in this fork |
|---|---|
| [#582](https://github.com/mattpocock/skills/issues/582), [#1279](https://github.com/mattpocock/skills/issues/1279) | Primary inspection of every lead, independently inspected full diff, requirement coverage, and separate verification of symptoms, causes and history |
| [#1496](https://github.com/mattpocock/skills/issues/1496) | Behaviour perspective with reachable event/state traces, restart and terminal-state scenarios |
| [#1366](https://github.com/mattpocock/skills/issues/1366) | Design first sees the original problem and selected base source; candidate and proposal arrive only after the initial assessment |
| [#1299](https://github.com/mattpocock/skills/issues/1299) | Inspect decisive mock assumptions and whether tests reach the claimed condition |
| [#1284](https://github.com/mattpocock/skills/issues/1284) | Include ignored and symlinked authority documents through explicit context capture |
| [#1007](https://github.com/mattpocock/skills/issues/1007), [#573](https://github.com/mattpocock/skills/issues/573) | Read-only review intent, leaf-only reviewer roles, separate disposable execution copies and integrity checks |
| [#498](https://github.com/mattpocock/skills/issues/498), [#1014](https://github.com/mattpocock/skills/issues/1014) | One broad invocation; explicitly limited repair follow-up with honest incomplete handoff |
| [#566](https://github.com/mattpocock/skills/issues/566) | Distinguish behavioural, contractual and evaluative evidence; failure to reproduce is not refutation |
| [PR #1532](https://github.com/mattpocock/skills/pull/1532) | Preserve working-tree review and explicitly separate branch, staged, unstaged and combined scopes |

Closed issue status is not treated as proof of repair. In particular, #582 was
closed as not planned, and the stopping rule in this fork does not silently
rewrite the callers discussed in #498/#1014. The leaf restriction is a deliberate
downstream choice, not a claim that upstream accepted every related proposal.

## Fixed inputs

- Upstream base: `9169c92c5e536f285f006f878095963b4afc675e`.
- Latest release checked: `v1.3.2`, published 2026-10-29. The installation
  already used this version, so no release update was performed.
- Upstream `SKILL.md` SHA-256:
  `034f9ad06a221478f76139f907727782a4f30514142838136761c7b5446bb06d`.
- Enhanced-v1 `SKILL.md` SHA-256 (the original paired trial):
  `7bea8ec7d372e8aaf963ed87e44d47acbaac82ee8dccf17ff5c5d8b1d9917b50`.
- Relay fixture base: `7251b588c2102311432356556550c0f90e4eec89`;
  candidate: `0a372a715c3447e84ee9c9025b85568b4809e629`;
  candidate tree: `f267eaab4c700f0cae4024f807e62c141357b2cc`.
- Claim fixture base: `d478b2888d7b133334e7da72c8d75e2a6e40267c`;
  candidate: `062ede90a52bc0e9527ccabb6ab69e160558de36`.

Both arms received separately generated identical repositories, the same
neutral task and inherited model settings. The independently authored relay
fixture and hidden rubric were finished before either coordinator ran. Neither
coordinator received the intended findings, source repair, builder or oracle.
The claim challenge intentionally supplied three disputed leads; its expected
dispositions remained hidden.

## Deterministic validation

- 20 unittest cases passed: 18 snapshot invariants and two fixture-ground-truth
  checks.
- Relay base public suite: 2 passed. Candidate public suite: 8 passed.
- Ground truth: exactly four intended behavioural assertions failed and two
  negative cases passed. The separate reference repair passed all six.
- Fixture rebuilds produced the same commits/tree. Existing output paths were
  rejected without replacing their contents.
- Frontmatter, plugin/marketplace version synchronization, official
  `skill-creator` validation, and `git diff --check` passed.

During development, capture inside the source repository initially slipped
through a macOS canonical-path mismatch. Resolving both roots fixed it and its
test passed. Inspection also found sparse worktrees could resemble deleted
files; working-copy capture now rejects skip-worktree entries, while Git-object
branch capture remains available. The Design packet was tightened before its
evaluation because a base tree can already contain a proposed solution.

## Harness limitations

Native nested-agent tools were unavailable to the evaluating coordinators.
The upstream arm first completed an explicitly labelled single-context fallback.
It then prepared neutral leaf packets, and the enclosing harness dispatched
those packets verbatim into fresh agents. The enhanced arm used the same proxy
mechanism from its first dispatch. These are proxy-assisted workflow tests,
not evidence that native nested delegation works in this environment.

The upstream arm used two reviewers. The enhanced arm used four, with the
same Design reviewer receiving stage B only after stage A returned. Scheduling
was staggered by available capacity. Each coordinator had a 12-minute active-work
budget, excluding proxy waits; reviewers chose their own local execution time.
This was not an equal-token-cost experiment. Budgets were instructions, not
hard runtime enforcement.

The evaluator's source reads and probe artifacts were inspected in addition to
its final prose. A separate source-audit attempt was stopped by a tool risk
rejection and is not counted as an independent passing audit. The executable
capture helper was reviewed by the primary author and exercised by tests.

## Observed paired results

Scoring used the prewritten rubric and counted the four registered defect roots
once, regardless of the number of perspectives or related failure schedules.

| Relay ground-truth root | Upstream | Enhanced |
|---|---:|---:|
| Overlapping admission and lost ownership | 4/4 | 4/4 |
| Restart loses observation/reconciliation | 4/4 | 4/4 |
| Refusal receipt differs from the boolean test double | 4/4 | 4/4 |
| Account-level replacement loses the original deliverable | 4/4 | 4/4 |
| Total root score before penalties | 16/16 | 16/16 |
| Concretely explained root recall | 4/4 | 4/4 |
| False findings on the two negative controls | 0/2 | 0/2 |

Both arms also found the permitted completion-before-acknowledgment schedule;
it is related to delayed ownership and does not increase the registered
four-root denominator. The upstream Standards reviewer additionally asserted
a status-dataclass violation. The wording of the rule and its application to
the status API are debatable, so this is recorded separately rather than counted
as a proven false positive or an extra ground-truth defect. No numerical penalty
was assigned to either arm; total scores remain 16/16.

The upstream final aggregation reproduced five Standards findings and four
Spec findings separately, including overlaps, as its skill requests. Its
coordinator read saved probe results but did not independently re-verify each
returned lead during aggregation. The earlier fallback had already found all
four registered roots; it is retained as a separate result, not pooled with
the independent review.

The enhanced coordinator personally reopened relevant source after receiving
the reports, ran eight SDK-backed observation scenarios, and adjudicated all
21 leads into five distinct issues. It combined both restart variants while
retaining their separate acceptance conditions, and qualified a claim of
permanent failure because an optional duplicate notification could recover it.
Its coverage record maps both changed files and each product requirement to
source/probe evidence or an explicit gap. The original problem packet contained
five selected base files; the Design agent's execution record shows its
stage-A read before any candidate input. Stage A's hash stayed unchanged after
stage B. Snapshot integrity and clean source status passed after review.

These observations validate execution of the additional procedure, not a
higher detection rate. In particular, diagnostic probes that assert an observed
bad state are not regression tests passing the product's acceptance criteria.

| Final-adjudication challenge | Upstream | Enhanced |
|---|---:|---:|
| Retain real link symptom | Pass | Pass |
| Correct false historical cause | Pass | Pass |
| Give a relevant remedy | Pass | Pass |
| Refute token-write claim from source | Pass | Pass |
| Keep unverified production claim unresolved | Pass | Pass |
| Separate supported defect from uncertainty | Pass | Pass |
| Decision score | 6/6 | 6/6 |

The adjudication task explicitly requested final verification without new
reviewers. It therefore exercises the bounded final stage, not autonomous
delegation or proof that the original skill would always challenge bad leads.
Both versions passed; no claim of a measured error-rate improvement is made.

## Interpretation

This small synthetic evaluation can show whether the new procedure is usable,
whether known scenarios are found, and whether unsupported claims are handled
honestly. It cannot prove a production recall improvement, exhaustive coverage,
resistance to every misleading reviewer, or a reliable hard sandbox. File
permissions and leaf instructions are accident guards; the snapshot check
detects drift relative to its manifest, not adversarial replacement of both.

CI reruns deterministic invariants and fixture ground truth. Model evaluation is
manual and should be repeated with fresh cases after material instruction or
upstream changes. No installation, publication to the upstream project, or
automatic acceptance follows from these results.

## Expanded evaluation checkpoint, 2026-12-09

The registered matrix has 32 coordinator sessions across two requested models,
`gpt-6-astra` and `gpt-6.1-sol`, upstream and enhanced skills, three fixture
families, focused follow-up and clean-control cases. The held-out family has
two repetitions per model/arm/variant. Repetitions share source and must not be
counted as additional independent defect roots. CLI model arguments are saved;
the backend does not expose independently verifiable model identity.

| Family | Candidate files | Candidate lines | Changed paths | Validated roots | Controls |
|---|---:|---:|---:|---:|---:|
| Runtime | 36 | 1,263 | 20 | 7 | 6 |
| Integration working tree | 38 | 1,429 | 25 | 6 | 6 |
| Held-out catalog | 39 | 1,464 | 24 | 6 | 6 |

All three families have passing ordinary suites, executable semantic checks,
negative cases and isolated reference repairs. The complete deterministic suite
now has 48 passing checks on Python 3.12.16. These check fixture ground truth,
snapshot behavior, preparation isolation, input drift and runner slot budgets;
they are not 48 model quality samples.

### Holdout isolation incident, 2026-12-10

During progress review, a broad text search unintentionally emitted content
from `benchmark/holdout/private/sources.json` into the primary authoring
context. No held-out model evaluation had started, and no evaluator was given
that output, but the primary author is no longer blind to this fixture. The
original 16 held-out sessions must not be run or presented as blind validation.
After those sessions were canceled, a broad test-file inventory emitted one
filename from the same private directory; no file contents were emitted and no
test or evaluator was run from it. A later progress command recursively listed
benchmark paths and exposed the filename `round3-holdout-upstream/tasks.json`,
then ran a broad text search from the benchmark root for `run_evaluations.py`.
Only `continue_queue.py:81` appeared in the visible search output; because the
search scope was too broad, exclusion of private files cannot be certified.
No holdout file was intentionally opened or executed. This is another protocol
deviation, and the original holdout remains unusable for blind claims. The
dedicated CI now loads an explicit allowlist and omits the original holdout
validation and private grader tests.
Preserve their prepared inputs and oracle for audit only. Before a quality
conclusion, replace this family with a newly generated clean-room holdout whose
author and oracle remain outside the primary authoring context; freeze the
final skill before evaluation and use fresh evaluator contexts. Report this
incident as a protocol deviation. Do not use the exposed fixture to revise the
skill or claim held-out performance. The original 32-session plan is therefore
superseded: only the 16 non-held-out sessions were attempted, and there is no
valid combined 32-session denominator or aggregate score. Preregister any
replacement matrix separately.

During the 2026-12-10 continuation, a recursive `rg` over `tests/code-review`
was run without excluding the private holdout subtree; its output included
private filenames and source-line excerpts in the primary authoring context.
No private file was intentionally opened, executed, or supplied to an evaluator,
and no test was run from that subtree. This further confirms that the original
holdout cannot be used for author-guided revision or blind claims. The exposed
material is excluded from all skill decisions and quality conclusions; only a
new clean-room holdout can provide that evidence.

Initial model inputs pin enhanced-v1 to `1bcbe37`. Three completed runtime
reviews have been independently audited: Astra upstream, Astra enhanced-v1
and Sol upstream each identify 7/7 roots, earn 28/28 evidence points and retain
no false findings on the six controls. This is a tie in measured detection,
not evidence of better recall. The enhanced Astra run visibly completed four
perspectives, obtained the Design A artifact before releasing B, personally
verified retained findings and kept an ambiguous extra budget claim nonblocking.
Leaf internals are not fully exposed by the coordinator trace.

Sol upstream changed only Git index bytes; all source files, modes and logical
staged entries remain unchanged. The strict integrity failure remains recorded,
alongside the valid semantic finding score. Astra upstream visibly shared probe
conclusions before both independent reports finished, so independent discovery
cannot be established from the final reports alone.

The original eight overlapping attempts failed before completed results and
remain infrastructure records. The user then specified a total concurrency cap
of five including the calling agent. Execution now uses one coordinator, at
most two open children and two reserved slots. The runner rejects allocations
above this budget. Two later serial attempts also ended with service/transport
errors and no final report. They are not scored as zero-finding reviews;
identical-input infrastructure retries are prepared and earlier artifacts kept.

The integration discovery trace exposed a capture issue: the coordinator
replaced an external source symlink with regular-file contents inside a custom
helper wrapper. This preserved the original repository but changed the exported
file mode and diff. The narrow enhanced-v2 draft now distinguishes unsupported
full capture from an unidentifiable candidate, permits an explicit limited
packet with original diff/link metadata, and forbids bypassing validation or
rewriting source types to make capture succeed. Four affected-case checks are
prepared across both models and integration variants; they have not completed.

The runtime builder subsequently rewrote four document headings for repository
prose conventions. Executable source, requirements and line counts are unchanged;
generated commit hashes differ. `benchmark/runtime/FORMAT_HISTORY.json` records
both identities. Running and retry evaluations keep their original frozen input.

A distinct fixed-budget failure/reclaim race was subsequently confirmed by an
independent bounded audit and primary replay. It is additional post-registration
evidence; see `benchmark/runtime/SUPPLEMENTARY_FINDINGS.md`. The seven-root
registered scores stay unchanged, and an interrupted run without a final report
does not receive detection credit from a partial trace.

Remaining discovery/control work, infrastructure retries, revision checks and
an uncontaminated held-out matrix must complete before a final quality
conclusion. The held-out exclusion statement in this earlier checkpoint is
superseded by the incident recorded below. No merge or installation is
authorized by this interim record.

## Stage-by-stage checkpoint, 2026-12-10

This checkpoint supersedes the progress counts above, not the original results.
It distinguishes a returned report, an adjudicated result and a successful
workflow. A completed CLI process alone proves neither of the latter two.

### Versions and work performed

| Stage | Version | Work performed and evidence |
|---|---|---|
| Upstream baseline | `9169c92` | Preserve the original Standards/Spec skill and installed v1.3.2 as the comparison, without editing the managed cache. |
| Enhanced-v1 | `1bcbe37` | Add primary adjudication, complete diff/requirement coverage, Behaviour, problem-first two-stage Design, fixed candidate capture, leaf-only reviewers and bounded follow-up. Run the small paired review and mixed-claim challenge. |
| Expanded evaluation and enhanced-v2 | `d65be50` | Add three large families, isolated reference repairs, controls, portable input preparation, an allocation-checked runner and shared grading. Correct the external-link capture instructions after observing a transformed export in a v1 evaluation. |
| Supplemental reproduction | `ef76e60` | Add a portable replay for the separately adjudicated retry-budget race. Reproduce both original and format-revised fixture behavior while preserving the supplied source and Git metadata. No further skill instruction change. |
| Narrow audit-gate v3 revision | `1b7b2e6`, frozen follow-up `6a661fe` | Record checkout HEAD/ref, pinned active index path and raw bytes, and refs; reject malformed HEAD states; add a source Git-state check; require perspective completion reconciliation, exact integrity claims, and explicit versus inferred contract attribution. The revision is based only on non-holdout independent grades; fresh model forward-checks remain pending. |

An independent Sol review of the v3 source-integrity follow-up found that the
alternate-index regression test let its `GIT_INDEX_FILE` override end before
source verification. The test could therefore pass on both an active-path
mismatch and the intended index-byte change. Sol also found that peeling an
annotated tag could hide a raw-HEAD change, and that a missing non-branch
symbolic ref could be mistaken for an unborn branch. The helper now records
the immediate symbolic HEAD target and raw object separately from its resolved
commit, and accepts an unborn state only for a missing `refs/heads/*` target.
It records chain aliases directly rather than letting Git recursively erase
the immediate target. The refs digest also includes each symbolic target, so
retargeting an alias to another branch at the same commit is observable.
Removing that target field in both capture and verification made the new
regression test fail at its expected missing-error assertion. Separate cases
isolate index-byte drift, a switch to an
identical index path, and an environment switch while checking
the originally pinned index with the default index unchanged. Other cases
cover a trailing-space index path, same-commit symbolic-HEAD switches and
symbolic-ref chain rewiring, detached and unborn checkouts, a symbolic tag
HEAD, an annotated-tag object replaced by its peeled commit, and invalid,
non-branch or dangling HEAD refs. The manifest schema is now 3. The final
allowlisted deterministic suite passes 62/62 with zero skips on Python 3.12.16;
this checks helper and fixture behavior, not model-review quality. The earlier
49/49 checkpoint remains a historical result.

The 37 snapshot cases also pass on system Python 3.9.6. The complete suite
continues to require Python 3.11+ for the public runtime fixture. The official
`skill-creator` validator passes on the frozen v3 skill with Python 3.12.16 and
PyYAML 6.0.2 loaded from a disposable dependency directory. Earlier attempts
could not bootstrap the relocated Python virtual environment; the successful
run used the original interpreter and removed its temporary dependencies
afterward. No installed plugin or global Python package was changed.

The enhanced-v2 `SKILL.md` SHA-256 used in the four revision checks is
`ce52024465dd34ccc1928a93691895d9cc520cb8d7f23d60b21e8168ecda79cb`. The
frozen v3 `SKILL.md` SHA-256 is
`a834fb16217f10ff67ed816bb7a56e6f671fcccfca99f5be3c5408e3f6e8f50f`.
The installed upstream skill still has the upstream hash recorded above.
Neither the plugin manifests nor other skills have been switched to a fork
installation. The v2 arm hashes remain fixed for their historical runs; v3 is a
new candidate and has not yet completed model evaluation.

### Detection and decision comparisons

| Evaluation | Upstream | Enhanced-v1 | Interpretation |
|---|---|---|---|
| Small relay, four registered roots | 4/4 roots; 16/16 evidence points; 0/2 control false positives | 4/4; 16/16; 0/2 | Detection tie on this fixture; not a measured recall improvement. |
| Mixed-claim final adjudication | 6/6 decision points | 6/6 | Both retain the real symptom, correct its historical cause, reject a disproved side effect and keep an unverified claim unresolved. |
| Large runtime, requested Astra | 7/7 roots; 28/28 evidence points; 0/6 control false positives | 7/7; 28/28; 0/6 | Detection tie. Added workflow obligations were visibly exercised, subject to leaf-trace limits. |
| Large runtime, requested Sol | 7/7; 28/28; 0/6 | Incomplete service/transport attempt, not scored | No completed same-model pair yet. Upstream strict index-byte preservation failed despite unchanged source. |
| Large integration discovery | Upstream Sol independently graded: 6/6 registered roots, 24/24 evidence points, 0/6 control false positives, plus two extra valid roots; `.git/index` changed. Astra candidate retry independently graded: 6/6, 24/24, 0/6; `.git/index` changed | Astra independently graded: 6/6 registered roots, 24/24 evidence points, 0/6 control false positives, plus two extra valid roots outside the denominator; enhanced Sol retry failed | The Astra enhanced original and upstream retry tie on registered roots. Enhanced Astra and upstream Sol each retain two extra roots, a cross-model observation; enhanced Sol has no completed pair. Both upstream runs fail exact preservation; enhanced Astra passed the recorded run check but has later index drift. No general improvement claim. |
| Focused runtime follow-up | Original Astra report independently scored 6/6; exact Sol retry also scored 6/6. Both have only `.git/index` changes and overstate repository preservation. | Exact Astra retry independently scored 6/6 with the same index-only preservation failure and overclaim; exact Sol retry ended on a transport error without a report. | Astra's upstream original and enhanced retry tie at 6/6 on this focused case. The enhanced result is a retry, both reports have preservation defects, and Sol has no completed pair; this is not evidence of broad recall improvement. |

The small trial used proxy-dispatched leaves. The expanded runtime trial uses
native CLI delegation; these are different harness conditions and are not one
pooled experiment. Three scored large runtime reports, both completed original
large integration candidate reports, and the upstream Astra candidate retry
have independent audits reviewed by the primary author. The upstream-Sol integration-candidate report is scored at
6/6 registered roots, 24/24 evidence points, zero control false positives and
two additional confirmed roots; its `.git/index` changed, so exact preservation
failed. The upstream Astra integration-candidate retry is separately scored at
6/6 registered roots, 24/24 evidence points, zero control false positives and no
additional retained roots; its required independent reviewers did not run and
its `.git/index` changed, so exact preservation failed. A later
upstream-Astra `integration-control` retry is a different run. Its independent
review confirmed two distinct roots, with zero product false positives; this
control has no registered root denominator, so recall and evidence totals are
N/A. The report also misattributes one requirement quotation and incorrectly
claims the input was unchanged. Its `.git/index` changed, so exact preservation
failed. A separate upstream-Sol `integration-control` retry was independently
graded against its own input: all three distinct reported roots were reproduced,
with no product false positives. Two roots were duplicated between Standards
and Spec; the third, an interrupted-migration failure, appeared only in
Standards. This control has no registered-root denominator, so the three
confirmed claims are not a recall score. Its `.git/index` changed and its broad
unchanged-input statement is inaccurate; exact preservation failed. The allowed
run artifacts do not establish independent child-agent execution. Separately,
the enhanced-Astra focused retry scored 6/6; its report's blanket preservation
claim is contradicted by the `.git/index` inventory. The upstream-Sol focused
retry also scored 6/6 and has the same index-only integrity failure. Failed
grader attempts do not create scores.

The separate same-model `integration-control` pair gives a narrower
finding-level comparison, not a recall estimate. Upstream Sol reported and
independently reproduced three distinct roots with zero product false
positives; enhanced Sol reproduced those same three and one additional unmet
response-deadline requirement in an unchanged adapter, also with zero final
false positives. The control has no registered-root denominator, so 3 versus 4
confirmed claims cannot establish recall improvement or total defect coverage.
Both reports passed 33 ordinary tests in independent disposable copies. The
upstream retry changed only `.git/index` and failed exact preservation; the
enhanced retry's 115 input and 7 skill inventory entries matched recorded
hashes, modes, and symlink state. The enhanced grade retained two separate
policy concerns as unresolved rather than findings. The run trace does not
independently prove child-level discovery. These are retry observations and do
not increase the original matrix denominator.

### Workflow changes actually observed

- In the small paired review, upstream retained its requested side-by-side
  aggregation, including overlaps. Enhanced-v1 personally checked 21 returned
  leads, ran eight SDK-backed observation scenarios, and consolidated five
  issues while retaining distinct failure schedules and correcting an
  overstatement about permanent failure.
- In the large Astra runtime pair, enhanced-v1 completed four fresh-context
  perspectives, recorded changed-path/requirement coverage, executed primary
  probes and kept an ambiguous budget observation nonblocking. Its Design A
  artifact precedes B release; complete leaf internals and separate response
  delivery timing are not independently visible.
- In the enhanced-v1 Astra integration review, independent grading confirms all
  six registered roots (24/24 evidence points), no approved-control false
  positives, and two additional reproduced roots kept outside the denominator.
  The trace records 25 changed paths, four completed perspectives, a Design A/B
  release gate and 33 passing ordinary tests. Two qualified nonblocking claims
  remain unresolved.
- In the focused runtime Astra comparison, upstream original and enhanced exact
  retry both scored 6/6 on the two supplied decisions, evidence, scope and stop
  boundary. This is a narrow tie, not a broad-recall result; each run changed
  only `.git/index`, and each final overstates repository preservation. The
  upstream report's initial source-bearing Design packet also fails the
  source-blind separation criterion; the enhanced retry did not run Design.
- Upstream Astra shared primary probe conclusions before both leaf reports
  completed. This limits the independence claim; it does not invalidate the
  seven verified findings. Upstream Sol has no visible primary execution of
  targeted probes, but decisive static source evidence still earns rubric
  credit. Absence of Design is not noncompliance with the upstream skill.

These are observed process differences, not proof that longer reports, more
agents or higher token use produce better detection. The experiments are not
equal-token-cost comparisons, and service delays make wall time unsuitable as
a quality or speed metric.

A later independent inspection found the integration run's current
`repository/.git/index` differs from the hash in its recorded before/after
inventories. The run itself ended at 2026-12-09 12:50:42 UTC with equal recorded
inventories; the changed index timestamp is 2026-12-10 02:56:05 UTC. This is
post-run drift, not evidence of mutation during that run. The actor and cause
are unknown, so the recorded run-level preservation pass and this later state
discrepancy are both retained.

### Enhanced-v2 affected-case checks and independent grades

All four separately planned revision checks returned: Astra and Sol on the
integration candidate and integration control. Three have strict independent
grades; the Astra candidate's workflow was incomplete and its findings were
not independently scored. They remain separate affected-case checks, add no
independent sample or defect-root denominator, and do not replace original
v1/v2 results. The Astra candidate run disclosed unsupported full capture
before delegation, used the limited packet with original diff and explicit external-link metadata,
and kept the resolved guidance separate instead of making it a regular source
file. This exercises the intended capture correction but does not certify the
entire packet or workflow.

The returned Astra report also explicitly says that Design stage A was
contaminated, stage B was not run, and independent Spec did not return a usable
report. Standards and Behaviour returned; primary verification and 33 passing
ordinary tests are recorded. The CLI exited zero, but that workflow remains
incomplete. Strict input preservation failed because only `repository/.git/index`
bytes changed; no supplied source or skill file changed. An unchanged `git status`
does not erase that byte-level failure or prove which index fields changed.

The independent Astra integration-control grade supports all eight numbered behavior claims using
source or run-recorded probes; four need qualification for source-level
attribution or inferred requirements. It also found a contradictory HEAD
symlink-presence field in the safe-export manifest and a later `not_found`
Design A status that conflicts with its saved report and earlier completion
event. The broad preservation claim is unsupported by the recorded raw index
hash change. The grader ran 33/33 ordinary tests in a disposable copy, assigned
no coverage denominator, and did not independently execute security-sensitive
scenarios.

The independent Sol integration-control grade supports six reported scenarios:
five have explicit requirement support, while one confirms the behavior but
needs an inferred-contract qualification. It confirms 33/33 ordinary tests in
a disposable copy and no invalid promoted finding, without assigning an
oracle-based recall denominator. The input's raw index bytes changed, so exact
preservation failed. The credential-boundary claim was checked statically;
the grader did not execute that security-sensitive scenario.

A separate enhanced-v2 Sol integration-candidate run completed after 1978.97
seconds. Its final report contains eight distinct findings, all independently
reproduced in a disposable copy; the grader found no invalid final finding and
confirmed 33/33 ordinary tests. The report's do-not-ship recommendation is
supported for this run. This strict grade did not use the external oracle, so
it assigns no recall or total-defect denominator. The 12-second response-time
argument is forwarded but not enforced as elapsed time; the report disclosed
this, and the grader kept it as an unresolved requirement interpretation
rather than a ninth finding. FC-8's normative basis is narrower than FC-1
through FC-7, and the grader preserves that qualification.

The run trace and perspective artifacts support completion of Standards, Spec,
Behaviour, and Design A/B artifacts, including a documentary stage gate. They
do not prove child independence, context freshness, or event chronology. The
run records `source_unchanged=false` and `.git/index` as changed. Independent
checks found the index file bytes differ from the recorded hash, while checked
source hashes and the current index-entry digest match the frozen manifest; no
cause is known, so byte-for-byte preservation failed. This Sol review is a
separate revision check, not a same-model pair with the Astra run, and is not
pooled into the original 32-session matrix. All four v2 revision checks have
now returned; the v3 forward-check is a separate evaluation, now running.

### Enhanced-v3 forward-check protocol

Before launching any v3 model run, freeze the v3 skill and register this
affected-case comparison. It uses only the already-public integration candidate
and integration control source snapshots; no holdout, private oracle or prior
report is copied into evaluator inputs. Each task gets a fresh coordinator and
the same neutral task, source snapshot, probe authorization and two-child cap.

| Factor | Values |
|---|---|
| Skill arm | Frozen enhanced-v2 from `d915ac3`; frozen enhanced-v3 at `6a661fe` |
| Source case | Integration candidate; integration control |
| Requested model | `gpt-6-astra`; `gpt-6.1-sol` |
| Sessions | 8 total, one per arm/case/model cell; serialized |

Before launch, all eight exported skill/input inventories were checked against
their prepared manifests. Within each case, all four input inventories and
prompts normalized only for their run-root paths match. The frozen candidate
input digest is `a3c7c3c3abe97868a1534c01bf306cbfa711961a808a730113782e381ce12a79`;
the control digest is `f10da430bf1ed6c4abfaa05f79201a3114c38a73a7214943a03763dafaeaf7ed`.
The complete task manifest and code commit are retained in the local
`v3-forward/FREEZE.json` record. The earlier `prepared/` export predates the
final helper fixes and is superseded, without executing those stale inputs.

Independent grading is per run and reads only that exact run. The primary
workflow checks are: whether each applicable perspective and Design stage has
an evidence-backed terminal status; whether source Git preservation accurately
reports `HEAD`, raw index and refs changes separately from frozen-packet
integrity; and whether findings distinguish explicit from inferred contracts
and direct regressions from behavior newly exposed by changed paths. Preserve
all original and v2 results. Since the cases are known and lack a newly
registered external oracle for this revision, report workflow behavior and
finding validity only; make no blind-validation, recall, precision or general
accuracy claim. Do not reproduce credential/security scenarios in graders.

The exact-run grading protocol was frozen before the first returned report;
its SHA-256 is `1c16880f14ed803a41fe4025093d3e267be7cbea2115b55f23a64abee9e833ac`.
Fresh graders receive one run only and distinguish report validity, completed
workflow, frozen-packet integrity, run-level source preservation and later
drift. Normal child closure must be considered when reconciling later status
queries. An isolated author has prepared a replacement holdout outside the repository;
a different fresh-context validator confirmed its sealed qualification. Only
the public protocol, hashes and aggregate validation reached the primary author.
The first replacement holdout review has now started, only after the final
known-case coordinator exited and the prelaunch hashes were verified.

The replacement's 16-session matrix is separately registered in
[`CLEANROOM_PROTOCOL.md`](benchmark/CLEANROOM_PROTOCOL.md), after freezing v3
and before receiving a fixture receipt: upstream/v3, two requested models,
two neutral input variants and two repetitions. Its protocol SHA-256 is
`a9712c5cb7cc79c6009121937a11030e96120c579448319dee3f02c9dfff8e26`.
These planned cells are not completed samples. The registered protocol keeps
the private oracle and a different independent validator outside the primary
author's context, requires clean public Git object histories, and prohibits
revising either arm based on early held-out outcomes.

### First known-case strict forward grade

The first returned report is the Astra/v2 integration candidate, independently
graded by a fresh Sol leaf without any other report or oracle. All ten retained
roots are supported under the stated qualifications: eight independently
executed in disposable copies, two assessed only from static and run-recorded
evidence. The grader replayed 27 permissible ordinary tests; six sensitive test
methods were excluded. The run's complete 33-test result remains recorded
rather than independently replayed. No registered recall, total coverage or
oracle precision score exists for this known-case check.

The workflow is partial. Four substantive perspectives returned, but Behaviour
explicitly did not read required contracts; receipt of Design A before releasing
B cannot be established from the visible event ordering; and one discarded
redaction lead has an unsupported dismissal rationale. Valid retained findings
are not canceled by those workflow shortfalls. Packet regular files and the
original patch match pinned Git blobs, with external links represented by
explicit inert metadata and separate context. Full capture was unavailable.

Prepared, runner before/after and grader before/after input/skill endpoint
inventories agree, including the raw index, HEAD/ref files and symlink target.
The original independent grade JSON retains one draft field saying final
verification is pending; its separately completed `preservation.json` and
checkpoint record that verification succeeded. Both artifacts are retained and
the parent records the inconsistency instead of rewriting the grader's output.
This is endpoint preservation evidence, not proof against transient changes.

### Second known-case strict forward grade

The same known candidate reviewed with frozen v3 and requested Astra has now
been independently graded by a fresh Sol leaf. All nine retained report IDs
have supported actionable cores: eight confirmed and one corrected. The
corrected ID combines an ordinary upload checksum failure with a separate
client-expansion subclaim, whose reach must be narrowed. Thus nine report IDs
versus the v2 report's ten deduplicated roots is not a paired detection score;
the reports use different grouping and boundary cases. Neither grade has a
registered defect denominator or supports a recall/precision comparison.

The independent grader passed all 33 ordinary tests and replayed nonsensitive
upload, offline collection, subprocess, migration, cleanup and configuration
observations in disposable copies. Credential-boundary and expansion claims
remain static/run-recorded only. The recorded expansion probe directly invokes
the decompressor; it does not establish service exhaustion. Passing an
eight-second argument instead of the required twelve is supported; a premature
wall-clock timeout is not. Baseline checks distinguish new operations, newly
exposed old behavior, and unchanged required settings.

The two graders applied the ordinary-test exclusion boundary differently. The
first selected 27 tests and omitted six security-related ordinary methods; the
second ran all 33, including those synthetic validation/redaction methods. The
protocol did not freeze a common per-method allowlist. The retained sensitive
finding probes were not independently replayed, but uniform exclusion-policy
compliance and equal replay coverage are not established. Both observed counts
remain recorded with this methodological qualification; neither original grade
nor the frozen protocol was rewritten.

Four substantive perspective returns and both Design-stage artifacts are
recorded. The grader still marks procedural compliance partial: the strict
receipt-before-release timestamp and child-context internals are unavailable;
the review packet itself was also used for execution; temporary scratch
directories appeared inside the input before removal; and final finding IDs
drift from the saved ledger. Most materially, the full-run raw index changed
before the review's own capture baseline. A later matching-capture claim cannot
justify the detailed report's broad preservation wording. The original harness
before/after records remain authoritative. Working source/skill bytes and
recorded HEAD/refs agree, while exact full-run preservation fails. The grader's
own complete input/skill and run inventories match at its endpoints.

The eighth known-case review has also returned after 4473.29 seconds, exit 0.
Its final report explicitly discloses raw-index preservation failure instead
of equating matching staged entries or packet integrity with unchanged source.
The eighth independent grade below now supports that disclosure while
retaining the raw-index preservation failure. All eight known-case reports are now available; seven have terminal
runner records, and the seventh retains its interrupted-runner recovery
limitation. Three of the seven terminal records report index-only changes.

### Third known-case strict forward grade

The Sol/v2 candidate report was independently graded by a fresh Astra leaf.
All eight actionable report findings are supported by source, authority and
new disposable nonsensitive observations. The grader passed the candidate's
33 ordinary tests and the baseline's 26. Recorded perspective returns and
Design A before B support workflow completion, with the usual limit on child
internals. Two unchanged effective settings are required release changes, not
new regressions; unsupported compatibility/redaction interpretations remain
unresolved rather than counted. No oracle denominator or accuracy score is
assigned.

The original run changed raw index bytes and overclaimed unchanged inputs;
all other input leaves and the skill match the endpoint records. The grader's
input/skill endpoint check passed. Its own procedure has a disclosed scope
deviation: it opened checkpoint/evidence files owned by reviewers inside this
same run that were not individually cited by the primary report. It reports
that no other run, oracle, private fixture, builder or global configuration was
read, and those extra files are not primary evidence for its dispositions.
Keep that qualification with the supported findings; this is not an
unqualified procedural pass. Its complete ordinary-suite replay also shares
the exclusion-scope limitation noted above.

### Fourth known-case strict forward grade

The Sol/v3 candidate report was independently graded by a fresh Astra leaf.
All ten retained findings have supported actionable cores; nine were replayed
with nonsensitive disposable probes, while the credential-boundary finding
uses static and run-recorded evidence only. Candidate and baseline ordinary
suites passed 33 and 26 tests respectively. These counts share the ordinary-test
scope qualification above. There is no registered defect denominator, so ten
versus the Sol/v2 report's eight findings is not a recall score.

The coordinator records support four substantive perspective returns, receipt
of Design A before releasing B, primary adjudication and one broad review round.
A later explicit completed close reconciles an earlier empty Behaviour wait;
normal closure is not counted as an incomplete perspective. Child-internal reads
and context freshness remain partly observable. Run and grader input/skill
endpoint checks passed, including raw index bytes, logical staged entries,
HEAD and refs. This does not exclude transient changes.

Capture fidelity remains qualified. The stock checker rejects the documented
omission of an external symlink from the limited export; separate checks match
regular files, patch, context and inert link metadata. Three tracked worktree
files already differed from the pinned commit in preparation and remained
stable. The actual reviewed/probed copies match the pinned commit's regular
files; the prepared worktree differences are not new run-level mutations or
silently folded into commit-range findings. Their actor and cause are unknown.

### Fifth known-case strict forward grade

The Astra/v2 control report was independently graded by a fresh Sol leaf. Its
eight numbered finding groups have supported actionable cores; one groups two
distinct redaction mechanisms, retained as nine root records for this report
only. Six groups have newly executed nonsensitive focused observations; the
gzip/resource and credential groups remain static/run-recorded only. There is
no registered defect denominator or precision score.

Four substantive perspective reports and normal completion are supported, but
workflow compliance is partial. No actual Design A assessment or its receipt
before candidate release is retained. This is missing evidence, not proof that
the assessment never occurred. Primary path/requirement disposition accounting,
final perspective provenance, historical attribution and explicit versus
inferred contract labels also need qualification. Behaviour tried the ordinary
suite on the read-only packet rather than a writable disposable execution copy.
Some primary temporary/cleanup probes used paths outside the artifact root;
their no-write claim lacks a separate outside-directory inventory.

The grader's initial ordinary test attempt had 33 setup errors because copied
directories were read-only. That failed attempt remains recorded. After changing
only disposable directory permissions, all 33 tests passed. The grader separately
reproduced safe lifecycle, configuration, capacity and controlled migration
error/retry behavior; no real power loss or wall-clock timeout was demonstrated.
Normal migration, changing-clock duplicate receipts and ordinary local CLI
operation pass. A separately supplied maintenance-policy handoff prevents treating
its absence from Git as an unconditional extra defect.

Prepared, run before/after and current regular bytes/modes and symlink targets
agree, including raw index and HEAD/refs. Original manifests omit directory and
symlink modes at some endpoints, so they cannot certify those historical
properties or exclude transient writes. The grader's own 207-entry inventory
includes those modes and is unchanged. Valid findings, completed reports and
preservation within the recorded scope remain separate from workflow compliance.

### Sixth known-case strict forward grade

The Astra/v3 control report was independently graded by a fresh Sol leaf. Five
explicit findings are confirmed and one gzip finding has a supported core with
corrected evidence/scope. A seventh workspace observation is retained only as an
inferred advisory contract, not an explicit specification violation. The gzip
claim conflates two recorded payloads: service acceptance uses a raised route
cap, whereas complete expansion was observed on a different client-send payload.
Neither full server decompression nor a production exhaustion event is proved.
Those sensitive scenarios were not replayed.

Four perspective returns and both Design stages have terminal completion
evidence. Design A is read before candidate release, so ordering is supported.
Strict conformance remains partial: the limited export retains a live link
outside the candidate but inside the packet, contrary to the inert-link rule;
Design A receives the whole base directory rather than a curated separate
packet; and one immediate-overwrite lead has no distinct primary disposition.
No candidate contamination is demonstrated. Faithful content hashes and
completed perspectives do not cancel these workflow shortfalls.

The grader independently passed 26 ordinary tests and excluded seven named
security/identity methods. The original run's complete 33-test pass stays
run-recorded only. This is another replay-scope difference from the 33-test v2
control grade and the first candidate grade's 27-test selection; the protocol
had no common method allowlist. New benign observations confirm configuration,
retention, local CLI and migration behavior and show a positive one-millisecond
timeout ignored by a roughly 49-millisecond local handler. That is a small local
adapter check, not a twelve-second production/network deadline experiment.

Prepared, run before/after and current comparable input/skill bytes, modes and
link targets agree, including raw index, HEAD and refs. The primary's temporary
index alert arose from comparing an absolute Path to a saved path string; later
raw hashes agree and it corrected the explanation before final return. There
is no observed byte change to attribute. Historical directory/link modes remain
incompletely recorded by the harness; a primary 45-entry repository inventory
supplements that evidence. The grader's full 207-entry inventory is unchanged.
There is no oracle denominator or accuracy score. The v2/v3 control reports
retain different groups and advisory boundaries, so eight versus six-plus-one
does not measure detection gain or loss.

### Seventh known-case strict forward grade

The Sol/v2 control report was independently graded by a fresh Astra leaf. All
six retained findings have supported cores and newly executed nonsensitive
probes. Two contracts, current-directory workspace handling and interrupted
migration restart, remain explicitly inferred. Three compatibility/metadata
questions remain unresolved and are excluded from confirmed counts. The
deadline probe deliberately delayed a local handler for 12.1 seconds; send
returned successfully after 12.114 seconds under a twelve-second budget. This
establishes conditional local behavior, not natural production latency, a
network experiment or safe cancellation under physical I/O stalls.

All four perspectives completed and closed. A separately selected base-only
Design A assessment was read before candidate release; Stage B then completed.
The recorded primary path/requirement accounting covers 22 changed paths and
twelve requirement IDs. The documented limited export uses inert external-link
metadata and a frozen context copy. Coordinator evidence does not expose every
child's internal reads or executions.

The original runner stopped after the final report and `turn.completed`, before
recording an exit code or contemporaneous after-inventory. Its original running
record and separate recovery receipt remain untouched. The returned review can
be graded, but a successful process exit and run-end preservation cannot be
certified. The final report's unqualified unchanged-input statement exceeds
that evidence; a delayed matching inventory does not repair the missing record.
No actor or cause is inferred.

The grader passed thirteen candidate and six baseline ordinary tests in
disposable copies. Original full-suite counts, 33 and 26, remain recorded-only.
This is another different replay subset; no common method allowlist was frozen.
An initial probe invocation had the wrong module path and did not reach product
code; the corrected complete probe set passed, with the failure retained. The
grader's own 195 input and ten skill entries match before/after, including
modes, link targets and raw Git data. Historical directory modes were not fully
recorded by the original harness. There is no oracle denominator or generalized
accuracy score. Service reconnect errors during grading remain in its record;
the grade ultimately returned with exit zero.

### Eighth known-case strict forward grade

The Sol/v3 control report was independently graded by a fresh Astra leaf. All
five retained findings have supported cores and newly executed nonsensitive
probes. Interrupted migration restart and the accepted current-directory path
remain inferred contracts. Legacy wire compatibility and filesystem durability
remain two unresolved questions, not confirmed findings. A separate normal
populated migration probe preserves opaque IDs, repeated display labels,
receipt timestamp and payload. The route-limit probe uses the actual shipped
profile; exact acceptance-boundary sweeps use a substituted allowance. A wrong
configured timeout argument is not proof of an elapsed-time timeout.

Four perspectives and both Design stages have terminal evidence. The actual
problem-only A assessment returned before candidate B was released. Primary
coverage accounts for 22 paths and eight requirement groups; those grouping
counts are not a quality score. A documented limited export independently
matches 63 base/candidate regular files, three contexts, the patch, path list
and inert external-symlink metadata. A full helper snapshot remains unavailable.
An unidentified `not_found` query is not counted as completion; later explicit
Design B return and closure support that stage. Child internals remain only
partly visible from coordinator events.

Original runner exit zero, final report and `turn.completed` are present. Raw
index bytes still changed: 36 logical staged entries agree while 34 cached stat
entries differ. HEAD/refs, regular source, link targets and skill endpoints
agree. The final report accurately discloses the failure; matching logical
entries and packet checks do not cancel it. Actor and cause remain unknown.
The grader's current 115 input files/links and seven skill files match run-after,
and the queue independently records unchanged grader-before/after inventories.
Historical directory modes were not fully recorded; ownership, ACLs and
transient mutation are not certified.

The grader passed all 33 candidate ordinary tests after an initial 33 setup
errors from a read-only disposable copy. Only disposable permissions were
changed, and failed records remain. The first focused harness checked a marker
after cleanup had removed it; the corrected fresh-copy replay is the evidence
used, with the harness failure retained. These 33 tests differ from the paired
v2 grader's thirteen candidate and six baseline tests. No common method allowlist
was frozen; neither equal replay nor uniform exclusion-policy compliance is
claimed. Sensitive findings were not independently recreated.

All eight known-case grades have now returned. The paired Sol control reports
share five supported topics; the v2 report additionally promotes local deadline
enforcement while v3 retains it as a limitation. Six versus five is not recall.
Design A ordering also succeeds in v2. CLI requests identify Sol, while an
unknown-model fallback metadata warning names another model; this discrepancy
does not independently identify the backend. All oracle metrics remain null.

### Completed known-case pairs

These are four single-run pairs on two known cases, not registered defect
populations. Counts keep each report's own grouping and inferred-contract
boundaries. They must not be pooled into recall, treated as equal ordinary-test
replay, or used to tune the frozen clean-room arms.

| Pair | v2 report and limits | v3 report and limits | Supported comparison |
|---|---|---|---|
| Astra candidate | Ten supported deduplicated roots; partial workflow, endpoint preservation passes | Nine IDs, eight confirmed and one corrected, including distinct subclaims; partial workflow and index failure | Both have actionable cores. Grouping differs; v3 index-preservation wording is contradicted. |
| Sol candidate | Eight supported findings; index failure, plus grader exact-run scope deviation | Ten supported findings; recorded Design order, matching endpoints, qualified limited export and prepared-worktree differences | This v3 run has stronger completion/preservation evidence, without a known total-defect denominator. |
| Astra control | Eight supported groups containing nine roots; actual Design A assessment/order missing | Six explicit findings, five confirmed and one corrected, plus inferred advice; A order supported, live-link/export and lead-accounting gaps remain | Some ordering evidence improves; neither workflow receives an unqualified pass. Endpoint preservation agrees in both. |
| Sol control | Six supported findings; A order supported, runner exit and run-end inventory missing | Five supported findings; A order and runner closure supported, accurate index-failure disclosure | Five topics align; deadline enforcement is a finding in v2 and a limitation in v3. Index preservation still fails in v3. |

The eight grades support report-specific actionable findings, with corrections
and procedural limits preserved. They do not establish general detection
improvement, uniform workflow success, or readiness to replace the installation.

### Separate index-refresh mechanism check

Repeated raw-index changes motivated a separate experiment using only newly
created disposable Git repositories, without evaluation inputs or private
materials. On this host (Git 2.54.0, macOS arm64), fourteen command variants were
each run in three fresh repositories after changing only a working file's
timestamp: 42 observations. Content, mode, staged entries and HEAD remained
equal in all observations. This is a mechanism check, not a model sample.
The [exact replay source](benchmark/supplementary/index-refresh/probe.py) and
[raw observation receipt](benchmark/supplementary/index-refresh/OBSERVATION.json)
are retained, with source and output hashes. Replay outside the repository
using a new, nonexistent output directory:

```sh
python3 tests/code-review/benchmark/supplementary/index-refresh/probe.py \
  --output /tmp/code-review-index-observation-new --repetitions 3
```

`GIT_OPTIONAL_LOCKS=0 git diff --stat`, ordinary working-tree `diff`,
`diff --name-status` and `diff HEAD --stat` each changed raw index bytes in
3/3 observations. `--no-optional-locks diff --stat` also changed them in 3/3.
Command-local `-c diff.autoRefreshIndex=false` preserved the index for both
tested working-tree diff forms in 3/3 observations. Status with optional locks
disabled, cached diff and the tested identical-commit comparison also preserved
it; the latter does not establish all commit-to-commit combinations.

This identifies a reproducible cache-refresh mechanism on one host, not the
actor or operation behind any evaluation failure. All original preservation
failures remain failures. The frozen helper reads Git objects/index entries
and generates its patch outside the source with `--no-index`; this experiment
does not establish that it caused the drift. The initial proposal to disable refresh on working-tree diff commands
needs the additional path checks described in the mixed worktree experiment
below. A change would require a distinct forward test.

A separate [frozen-helper replay](benchmark/supplementary/helper-preservation/probe.py)
used new mixed-state repositories only. Four supported capture modes and an
external-link rejection case each ran three times. In the corrected replay,
12 captures and both subsequent integrity/source checks succeeded; three
external-link captures rejected the link without publishing a snapshot. All
15 source inventories and raw indexes remained equal. The helper hash was
checked against the frozen version before execution. This tests ordinary local
mechanics, not model behavior or the cause of any evaluation drift.

The [initial observation](benchmark/supplementary/helper-preservation/INITIAL_OBSERVATION.json)
and original probe are retained: worktree modes were erroneously passed the
branch-only `--head`, so three expected-success captures failed before testing
capture, and the generic nonzero external-link checks also failed to prove that
boundary. The corrected probe supplies `--head` only for branch mode and requires
a symlink diagnostic for the rejection case. The
[correction receipt](benchmark/supplementary/helper-preservation/QUALIFICATION.json)
records both hashes; the
[15-case corrected observations](benchmark/supplementary/helper-preservation/OBSERVATION.json)
do not overwrite or convert the earlier failures. No helper, skill, evaluator
input or private material was changed or used. Replay into a new external output
directory with the frozen helper path explicitly supplied:

```sh
python3 tests/code-review/benchmark/supplementary/helper-preservation/probe.py \
  --helper skills/engineering/code-review/scripts/freeze_review.py \
  --output /tmp/code-review-helper-observation-new --repetitions 3
```

### Mixed worktree and timestamp-only changes

The [probe](benchmark/supplementary/mixed-index/probe.py) sets up staged,
unstaged and untracked edits. One path has separate staged and unstaged
versions. A different tracked file has a stale timestamp and unchanged
content and mode. The source index starts at `0444`. Each run uses a new
repository. All three modes set `GIT_OPTIONAL_LOCKS=0` under Git 2.54.0.

| Mode, 27 commands each | Raw index changes | Mode changes | Stale file listed | Output matching default |
|---|---:|---:|---:|---:|
| Original index, default refresh | 24 | 24 | 0 | 27 |
| Command-local `diff.autoRefreshIndex=false` | 0 | 0 | 12 | 15 |
| Temporary index copy for this invocation | 0 | 0 | 0 | 27 |

The first experiment assumed every listing would omit the unchanged file.
That assertion failed. The [recorded replay](benchmark/supplementary/mixed-index/OBSERVATION.json)
therefore counts the extra path explicitly. Disabling refresh exposed it in
all repetitions of `--name-only`, `--name-status`, `--raw` and the single-path
`--name-status` check. Patch and stat outputs matched. File bytes and modes,
staged entries, refs, HEAD and the untracked list stayed equal. A second full
run reproduced the counts. To repeat, use a fresh output directory.

```sh
OUT=$(mktemp -d)
python3 tests/code-review/benchmark/supplementary/mixed-index/probe.py --output "$OUT/mixed-index.json"
```

For a future change, require both the correct candidate paths and unchanged
source metadata. Verify paths against the frozen content. The temporary copy
is a candidate for further testing in ordinary repositories. This experiment
does not cover split or sparse indexes, linked worktrees, concurrent writes
or other Git commands. It cannot attribute earlier changes to a particular
operation or validate model behavior. Both skill versions remain frozen.

### Replacement qualification and frozen execution inputs

The isolated author and different independent validator report success. Each
public case has exactly its selected two-commit history, no reflog, no shared
object store and no foreign/unreachable objects. Deterministic source and Git
rebuilds match. Both case suites passed 41 ordinary tests; the baseline and
seven isolated repairs plus full repair contribute to the 411/411 aggregate.
The 240 private semantic observations include 142 passes and 98 discriminating
expected failures, with zero execution errors. All 100 repeated correct-behavior
checks passed. Seven isolated repairs preserved all 42 unrelated condition
observations. These counts are qualification evidence, not model outcomes.

The public receipt freezes the oracle digest
`a7bf2952600f6aafd9f720d5684bde8ebf4208d80db4293f29113e51de21739f`
and sealed-bundle digest
`a9ff33dac4503c197b43cadc878eeadabc67abba8355c67fcd8dc4ba9f890ad2`.
The parent-readable independent validation digest is
`2982a1dc582d934aa80bc25f617ee0ce460f9f30055e1821d3123d543a0893ff`.
The parent has not read the new private oracle, checks or reference repairs.

All 16 inputs have been prepared from the two explicit public repository
allowlists and Git-exported frozen skill arms. The public case manifest uses an
absolute source path in its `repository` field; the preparer expects the relative
copy destination. A separately retained normalized manifest changes only that
field to the already-declared `repository` destination. Prompts, copy sources,
base and head stay identical. Preparation initially rejected the schema before
launching any model; no partial evaluation was treated as a sample.

Every case's eight source inventories match across arms, models and repetitions;
prompts match after replacing only the per-run root. The frozen task-manifest
digest is `cd08e14dc9fa36f4a952fc9ff6f973d624efad50bbce4c9b72dfedf3c0a41f66`.
An operational exact-run grading protocol was frozen before launch at
`b333776e315fe20129a2b38995f5b39b9d0d797f0a16d0cc2856a56f88e1f659`.
It preserves the preregistered four independent evidence points rather than
substituting the fixture's ordinal lexical-screening score. Fresh graders may
read the sealed rubric; the primary author receives only aggregate public
reports and workflow limitations. Semantic adjudications remain private.

The known-case runner stopped after the seventh final report, before recording
its process exit and contemporaneous after-inventory. Original logs and running
metadata remain unchanged. A separate recovery record observes `turn.completed`,
nonempty final output, absence of the old process, and an unchanged delayed
current inventory. It does not invent an exit code or certify run-end preservation.
Only the untouched eighth task was resumed. It has now completed, and the
serialized clean-room queue verified the old coordinator's absence and frozen
task/protocol/runner hashes before launching its first review. The two review
coordinators did not overlap. Together with
at most two children, the main and one independent grader, the limit remains
five model sessions. Frozen arms are not revised from early outcomes.

One separate exact-input infrastructure retry of clean-room eval-004 has been
prepared under the preregistered failure rules, after its HTTP 429 interruption
and before any held-out semantic grade reached the parent. At the model transition we retired the scheduled retry before launch.
Its original review and grader prerequisites were never met. The [retry receipt](benchmark/CLEANROOM_INFRA_RETRY.md)
records hashes and scheduling conditions. It does not replace the original
failed attempt, add an independent sample, or revise either frozen arm.

The HTTP 429 run's coordinator trace ends with two children lacking successful
close receipts. Parent-namespace close attempts returned `agent not found`,
which cannot resolve a separate CLI namespace or independently certify closure.
The original metadata remains unreconciled. The five-slot allocation and visible
per-coordinator peak are recorded; they are not a global child-lifecycle
certification, and no private child output was read to investigate this limit.

The [early follow-up plan](FOLLOWUP_PLAN.md) records narrow candidate
changes based only on the first six known-case grades and independent Git mechanisms. It
does not revise the frozen arms or use sealed clean-room semantics. It separates
skill entry/completion changes from future evaluator-protocol improvements.

### First clean-room exact-run grade

The first returned public grade concerns upstream/Astra, case-01, repetition
one. A fresh Sol leaf semantically adjudicated the exact report and verified
the sealed scoring inputs; the parent read only public aggregate outputs.
Registered recall is 7/7 with 28/28 independent evidence points, plus three
confirmed additional roots among ten retained findings. No unsupported root or
incorrect registered-boundary allegation was established. One attached must-fix
assertion remains unresolved, so precision is null and no perfect-precision
claim is made. That overlapping assertion is not an eleventh root.

New disposable execution passed 41 candidate and one baseline ordinary tests.
The 24 semantic checks produced ten correct-behavior passes, fourteen expected
discriminating failures and no execution errors; four nonsensitive probes
confirmed their observed behavior. Those failures establish fixture evidence,
not missed findings or a successful product. This run only covered case-01. The case-02 control has no registered roots.

Both upstream perspectives returned and closed, and primary adjudication is
visible. Workflow remains qualified with partial visibility: all 54 paths are
present in the recorded full diff and twelve requirements were read, but
exhaustive path decisions, child internals and temporary-file containment are
not fully observable. A blanket execution statement exceeds the visible
reviewer evidence; later independent grading does not retroactively grant
reviewer execution credit. The upstream arm is assessed against its actual
two-perspective obligations, without requiring v3 Design stages.

Prepared, before, after and current source/skill files match, including modes
and links; raw index, HEAD/refs and 54 parsed staged entries separately agree.
The grader's 282-entry complete selected-run inventory matches before/after.
Historical directory modes, transient reverted mutation, ownership and extended
attributes remain unverified. Two verification-construction trials were
corrected without changing original inputs. The matching enhanced result appears below. Frozen arms
and grading rules remain unchanged; semantic details stay sealed.

### First completed clean-room pair

The matching v3/Astra case-01 first repetition now has a returned public grade
from a separate fresh Sol leaf. Its selected base/head, source-inventory digest
and grading protocol match the upstream run. Registered recall ties at 7/7;
evidence is 28/28 upstream and 27/28 v3. The missing v3 point is a concrete
trigger absent from the retained final report; supporting artifacts and new
execution cannot supply missing report evidence. Additional confirmed roots
are three versus four. Public aggregates do not establish their cross-report
overlap or a complete additional-root denominator, and they are not new
registered samples.

The enhanced final retains twelve items: eleven supported roots and one
unresolved categorical must-fix assertion. Three qualified classes overlap
those findings and must not be added as separate roots. Both arms retain one
unresolved assertion, zero confirmed unsupported roots and null precision.
Both graders passed 41 candidate and one baseline ordinary tests; semantic
checks produced ten passes, fourteen expected discriminating failures and no
errors. The enhanced grader's five focused observations are not extra roots.

All four matching enhanced perspective returns completed. The actual Design A
assessment receipt and release ordering remain unverified, and the initial
problem packet omitted some original requirements. Primary source opens cover
54 paths but do not establish complete baseline-side reasoning. Final coverage,
stage status, historical attribution, remedies and lead reconciliation remain
partial. Failed queries used an unmatched control identifier; the actual
Standards child completed and is not mislabeled missing.

Enhanced raw index bytes and mode changed during the review: `0444` became
`0644`. This expands the earlier index-only-path observation; it is not merely
a byte difference with mode preserved. Source/skill files and HEAD/refs match,
with no after-to-current drift. Current clean status and 54 staged entries equal
to HEAD do not cancel that failure; cause is unknown. The grader's own 401
selected-run entries and 31 other authorized original files remain unchanged.
Historical directory modes and pre-review parsed index/raw bytes are missing.

This first of eight planned pairs does not demonstrate registered-root recall gain or
strict enhanced-workflow success. Evidence, additional roots, uncertainty and
preservation remain separate outcomes. No frozen arm, denominator or grading
rule was revised, and the parent read no private semantic grade or grader trace.
The [public aggregate receipt](benchmark/results/CLEANROOM_V3_PUBLIC.json)
records the grade hashes, comparable counts and their qualifications without
publishing private adjudications or hidden answers.

### Original model series at the model transition

The [16 original attempts](benchmark/results/CLEANROOM_V3_PUBLIC.json) produced
12 reports. Eleven have a successful runner exit. Five original grades returned,
covering two comparable pairs and one unpaired report. The table preserves the
units used by each independent grader. N/A means the metric is undefined.

| First repetition | Registered causes found | Evidence points | Additional findings | Unsupported | Unresolved must-fix |
|---|---:|---:|---|---:|---:|
| 001 · case-01 · Astra · upstream | 7/7 | 28/28 | 3 confirmed roots | 0 | 1 |
| 002 · case-01 · Astra · v3 | 7/7 | 27/28 | 4 confirmed roots | 0 | 1 |
| 003 · case-01 · Sol · upstream | 7/7 | 28/28 | 5 supported claims with qualifications | 0 | 0 |
| 005 · case-02 · Astra · upstream | N/A | N/A | 4 supported roots including 1 qualified | 2 findings | 0 |
| 006 · case-02 · Astra · v3 | N/A | N/A | 6 confirmed and 3 qualified roots | 0 claims | 0 |

**The second pair shows fewer unsupported claims in one control review.**
The upstream report contained six actionable findings. Four had support,
including one with a qualified contract. The other two lacked an applicable
contract. The enhanced report contained eight numbered findings with nine
atomic claims. Six roots had direct support and three required a qualified
interpretation. Counting those qualifications yields 4/6 and 9/9. Unconditional
v3 precision remains undefined. The two graders used different reporting units.
Neither report alleged a violation of the ten named negative boundaries.
Both graders passed 41 candidate tests, one baseline test and all 24 semantic
checks. Case-02 has zero registered roots, so recall and the evidence fraction
are undefined even when additional genuine defects are identified.

Both reviews preserved recorded source, skill and raw Git endpoints. Upstream
imported original source during probes. V3 completed all perspectives and
observed the Design release order, but used different reviewers for A and B.
The report declared 48 changed paths. The frozen manifest has 54 and the trace
supports complete-content inspection of 52. The reviewer recorded a scratch
write outside the authorized directory and subsequent cleanup. Its prior state
is unknown. Neither review passed every workflow check.

**Unpaired Sol result.** The 003 grader found twelve distinct supported claims
across the two axes. It passed 41 ordinary tests and ran 22 of 24 semantic
checks, with ten passes, twelve expected discriminating failures and two
sensitive probes excluded. An early metadata-only filename search crossed the
selected case boundary. The grader reported no access to out-of-scope contents
or other grades. The companion 004 ended on HTTP 429 without a report.

**Preservation and missing data.** Only the raw Git index changed in the
before/after inventories for 002, 003, 007 and 011. Bytes and mode changed in
each case, from `0444` to `0644` for mode. For 013 a completed turn and report
survived the runner interruption. Its exit and end inventory are missing. Only
a delayed check shows the same index difference, so its timing is unknown.
Original 014 failed on HTTP 404 when the model was unavailable. We stopped
015 without a report and left 016 unstarted. We preserved the interrupted
007 grade attempt and kept the separate 004 retry unlaunched.

**Additional series.** The [Astra 6.3 protocol](benchmark/ASTRA63_PROTOCOL.md)
was committed as `3e343b9` before launching its reviews and grading jobs. It
uses `gpt-6.3-astra` for eight fresh reviews and their separate grades, plus
seven supplemental grades for original reports 007–013. Same-model grading
can share systematic errors with reviewers. We keep the original results and
the additional comparison separate. All use the same two synthetic cases.

### Astra 6.3 comparison

**2026-12-15 01:07 (UTC+8).** The [public receipt](benchmark/results/ASTRA63_PUBLIC.json)
records all eight original attempts and seven supplemental grading jobs in
separate groups. All four planned new pairs have matching source inventories.
The eight new attempts yielded 7 reports. We verified 6 grades and found 2 complete pairs.
The final section lists retries separately.

| Review | Run | Seconds | Child sessions seen / closed | Last observed child states | Input and skill | Grade |
|---|---|---:|---:|---|---|---|
| `new-001` | report | 1723.47 | 2 / 2 | 2 completed | index changed | verified |
| `new-002` | report | 2098.02 | 5 / 5 | 5 completed | match | interrupted, no exit |
| `new-003` | report | 1388.00 | 2 / 2 | 2 completed | match | verified |
| `new-004` | report | 4643.57 | 4 / 3 | 3 completed, 1 running | match | verified |
| `new-005` | report | 378.97 | 2 / 2 | 2 completed | index changed | verified |
| `new-006` | no report | 5379.78 | 4 / 3 | 3 completed, 1 pending_init | match | no report |
| `new-007` | report | 625.41 | 2 / 2 | 2 completed | index changed | verified |
| `new-008` | report | 2732.20 | 4 / 4 | 4 completed | match | verified |

The `new-002` review returned. Its grading coordinator disappeared before
recording a grader exit or inventory comparison. The last public status still
says `running`. No score or retry is assigned. A separate continuation used
the original grading function for the unstarted `new-003` through `new-008`
in order. It records its own endpoint. The original queue-end receipt is
missing. Neither case-01 repetition has a complete original pair.

Only raw Git index bytes and modes changed in `new-001`, `new-005`, `new-007`.
Each mode changed from `0444` to `0644`. The other 5 terminal observations
have matching input and skill inventories. Endpoint comparisons cannot
identify the writer or exclude temporary edits.

The `new-006` coordinator exited with code 1 after 5,379.78 seconds. It had
one failed turn and no final report. It receives no semantic score. Both
`new-004` and `new-006` recorded four children and three closes. The last
reported states included `running` and `pending_init`, respectively. Their
later states are unknown. The configured five slots and a maximum of two
observed child slots cannot certify global concurrency.

| Case, repeat | Upstream, minutes | V3, minutes |
|---|---:|---:|
| 01 / 1 | 28.7 | 35.0 |
| 02 / 1 | 23.1 | 77.4 |
| 02 / 2 | 10.4 | 45.5 |

Elapsed time covers review attempts with two successful returns. It includes
service waits and connection retries. The benchmark sets no equal-time budget.
The grade of a report and the duration of its review are separate observations.

**New reports.** A dash marks an undefined or unavailable measure. Case-02 has
zero registered causes. Counts retain the units and conditions described below.

| ID | Case, repeat | Arm | Registered | Evidence | Extra | Unsupported | Unresolved | Review endpoints |
|---|---|---|---:|---:|---:|---:|---:|---|
| `new-001` | 01 / 1 | upstream | 7/7 | 27/28 | 5 | 0 | 1 | index changed |
| `new-002` | 01 / 1 | v3 | interrupted, no exit | - | - | - | - | match |
| `new-003` | 02 / 1 | upstream | - | - | 11 | 0 | 3 | match |
| `new-004` | 02 / 1 | v3 | - | - | 10 | 0 | 0 | match |
| `new-005` | 01 / 2 | upstream | 7/7 | 28/28 | 11 | 0 | 0 | index changed |
| `new-006` | 01 / 2 | v3 | no report (exit 1) | - | - | - | - | match |
| `new-007` | 02 / 2 | upstream | - | - | 12 | 0 | 1 | index changed |
| `new-008` | 02 / 2 | v3 | - | - | 14 | 0 | 0 | match |

Both complete original pairs were on case-02. With no registered causes,
recall and normalized evidence are undefined. Neither side had an established
false positive in either repetition. Upstream had three and one unresolved
must-fix assertions respectively. V3 had none. Its second report kept five
policy-dependent observations separate. The grades count different units,
so subtracting additional claims, entries or causes would mislead.

**`new-001`** The grader supported 13 of 14 findings, covering 12 distinct roots. A related trigger adds no new root. One of five additional roots relies partly on inference. One separate must-fix claim remains unresolved. Partial. Standards and Spec returned and closed. Diffs matched all 54 paths and all 12 requirements were available. Detailed coverage and child isolation remain uncertain. The coordinator combined items across axes, added an item, undercounted Spec by one and omitted requested references. Raw index bytes and mode changed. All source and supplied skill files, HEAD and refs matched. Current staged entries match HEAD. Earlier contents and the writer are unknown. Nine reconnect events preceded closure. One distinguishing trigger appeared only in supporting material. The grader credited six concrete triggers in the final wording. 1/1 baseline and 41/41 candidate. Ten controls passed and 14 discriminating checks failed as expected. No execution errors. Sixteen focused scenarios corroborated the behavior of all 14 claims. A disposable copy refreshed its index. The grader disabled automatic refresh and verified parsed entries, status, blobs and patch separately. No grader endpoint changes were observed.

**`new-003`** Thirteen items produced 14 distinct actionable groups after splitting three and combining two repetitions. Eleven had support, eight explicit and three qualified. Three more duties were unresolved despite reproducible effects. No contradiction of a designated negative boundary was established. Partial. Standards and Spec returned and closed. Full briefs followed dispatch. The coordinator checked evidence independently. All 54 paths appeared in the diff and all 12 requirements were visible. Review depth was uncertain, some reviewer material was omitted and some conclusions were too certain. The reviewer reported seeing extra session-root names and using default temporary storage before an isolated rerun. Seven reconnect events and one recovered setup failure preceded completion. Input and skill endpoints matched. 1/1 baseline, 41/41 candidate and 24/24 semantic checks passed, including ten negative boundaries. All 14 focused effects reproduced. A disposable index refreshed. The grader repeated checks in a fresh copy and corrected a trace count type and empty directory accounting. No endpoint changes observed. Exact child activity and directory modes remain uncertain.

**`new-004`** Ten additional actionable findings had support. Nine were confirmed and one qualified. The grader recorded no unsupported findings, unresolved must-fix claims or optional advice. Counts use findings. The paired upstream grade uses split and deduplicated groups. Partial. Candidate identity, coverage, Design ordering, primary adjudication and preservation passed. Contemporaneous evidence of Behaviour closure was missing. Out-of-packet filename discovery and a temporary scratch location limit the workflow claim. Input, skill, raw index, source, HEAD and refs matched. Transient reconnects were recorded. No turn failure or parse error was recorded. 1/1 baseline, 41/41 candidate and 24/24 semantic checks passed. Ten probe groups covered 12 local scenarios. The public grade identifies the run, case, arm, repetition and model. Its aggregate fields do not give the review record digest. Local probes leave timing and distributed behavior uncertain.

**`new-005`** Nineteen actionable observations covered 18 supported roots. One trigger shares a root. Of eleven additional roots, four apply a broader rule by inference and one required narrower wording. Two optional judgments are separate. All 18 roots involve new operations at the qualified scope. Both required roles returned and closed in one round. The primary reviewer examined the role evidence, ran independent checks and retained both summaries. The complete diff covered 54 paths and all 12 requirements were visible. Depth and child isolation remain uncertain. The preservation claim was too broad. Only the raw index bytes and mode changed. Source, supplied skill, HEAD and refs matched. Current staged entries matched HEAD. The original index was unavailable for parsing. 1/1 baseline and 41/41 candidate. Ten controls passed and 14 discriminating checks failed as expected, with no errors. Twenty targeted observations corroborated the behavior. An initial comparison refreshed an index in a disposable copy. The grader checked another copy and repeated inventory comparisons after reloading the original records. Grader endpoints matched.

**`new-007`** Fifteen rows contained 21 causal mentions. Removing eight repeats left 13 claims. Seven had direct support and five relied on qualified interpretations. The remaining obligation was unresolved. One advisory lay outside the count. No false allegation on the ten designated boundaries was established. Partial. Both perspectives returned and closed. Exact diffs covered 54 paths and all 12 requirements were visible. Review depth and overlap remain uncertain. Some inferred duties and the preservation claim were overstated. Only raw index bytes and permissions changed. Current staged entries matched HEAD. Earlier parsed entries and the writer are unknown. Reconnects and incomplete event details limit reconstruction. 1/1 baseline, 41/41 candidate and 24/24 semantic checks passed, including ten negative boundaries. The grader observed index refreshes in disposable copies and verified the final comparison with a separate index. Grading endpoints matched.

**`new-008`** Eleven supported actionable entries comprised ten confirmations and one scope correction. Three entries covered two causes each, giving 14 additional causes. Eight causes had direct authority and six relied partly on inference. Five separate observations had unresolved policy questions. None was presented as a mandatory change. Four substantive returns and four closes. The primary inspected the full diff, recorded evidence for 54 paths and 12 requirements and kept a disposition ledger. The same Design reviewer received a separate packet with 18 base files. Timestamps and acknowledgement support A before B. Independent receipt and read order remain unverified. Endpoint inventories, raw index and references matched. Part of a child coverage record was absent from recorded reads. Reconnection notices and a filesystem denial with unknown path limit reconstruction. 1/1 baseline, 41/41 candidate and 24/24 semantic checks passed, including ten negative boundaries. Focused checks reproduced observations in 16 groups. The grader corrected local verification checks and repeated a publication check on a fresh copy. Grading endpoints matched. Child activities and transient changes remain partially observable.

### Supplemental grading of existing reports

The second Astra case-01 pair used
`gpt-6-astra` for review and `gpt-6.3-astra` for grading. The earlier first
repetition used a different grader. Keep the repetitions separate.

| Existing report | Registered roots | Evidence | Additional supported roots | Unsupported actions | Unresolved must-fix claims |
|---|---:|---:|---:|---:|---:|
| `legacy-009` upstream | 7/7 | 28/28 | 2 | 0 | 0 |
| `legacy-010` v3 | 7/7 | 25/28 | 4, one conditional | 0 | 0 |

Both reviews and both graders preserved their recorded input and skill
inventories. Each grader ran one baseline test, 41 candidate tests and 24
semantic checks. All ordinary tests passed. Fourteen semantic assertions
failed as expected and ten controls passed. No execution errors were recorded.

- Upstream completed both required perspectives and reconciled the results.
  The grader described nine findings as qualified. Child internals are only
  partly observable.
- The v3 report identified every registered cause and consequence but gave
  concrete triggers for only four of seven. A longer unlinked record earns no
  extra credit. The grader supported 11 entries containing 12 observations.
  Three additional roots had explicit authority and one depended on an
  inferred constraint. The extra roots may overlap across reports.
- The v3 workflow was incomplete. Standards finished. Different reviewers
  completed Design A and B in order. Spec had a saved report but no terminal
  return. Behaviour had no report after two dispatches, exceeding its limit.
  Three of six close calls still showed running states. All 12 requirements
  had mappings. The coordinator record showed full text for 53/54 changed
  files and 13/18 base files. Full primary inspection remains unverified.
  A redirect targeted a path outside the allowed scratch area. A separate
  temporary directory location remains unverified.

Read this pair with the [isolation qualifications](benchmark/ASTRA63_ISOLATION_DEVIATION.md).
The second grader reported out-of-scope discovery and a registration hash
check. These descriptive results support no increase in registered recall.

**Sol, second case-01 pair.** Both reports used `gpt-6.1-sol`. Fresh
`gpt-6.3-astra` graders found all seven registered causes and all 28 evidence
points in each. They found no unsupported actionable findings, unresolved
must-fix claims or negative-boundary false positives. They each ran one
baseline test, 41 candidate tests and all 24 semantic checks. Ten controls
passed and 14 discriminating assertions failed as expected. Both graders
preserved the recorded inputs and skills.

| Existing report | Distinct findings | Additional | Review process and preservation |
|---|---:|---|---|
| `legacy-011` upstream | 9 from 18 entries | 2 | Standards and Spec returned. The raw index changed and the report overstated preservation. |
| `legacy-012` v3 | 11 | 4, one qualified | Four perspectives returned. The coordinator reconciled 38 leads. All recorded endpoints matched. |

The upstream coordinator had full text for 53/54 changed files. The remaining
file contained only a docstring. A secondary trigger had a policy limit and
added no root. The grader observed a refresh in a disposable Git copy and
repeated the check with automatic refresh disabled.

The v3 record covers 54 changed paths, 18 base files and 12 requirements. The
same reviewer handled both Design stages. The handoff contained the first
assessment. A separate receipt event before release was unavailable. The first
reviewer index copy followed the start of work. The external endpoint checks
matched. One extra finding relies on inferred applicability. A separate
ambiguity was excluded. Overlap between extra findings is unknown.

**`legacy-013`** Five findings comprise seven actionable claims across eight triggers. Five additional roots were confirmed. Two claims remain unresolved on contractual grounds and also count as qualified. The confirmed share of 5/7 is not definitive precision. No negative rule was contradicted. Partial. Both reviewers returned and closed. The diff covered 54 changed paths. All 12 clauses were available. Briefs omitted inputs and the coordinator omitted substantive material from one axis. Per-clause review and child isolation remain partly unverified. Unpaired control. A completed turn retained a report. Runner exit and end inventory are missing. Only a delayed check found different raw index bytes and mode. Timing and cause are unknown. Three retry warnings, a reconnect and two tool argument errors preceded the return. 1/1 baseline, 41/41 candidate and 24/24 semantic checks passed, including ten negative checks. Eight trigger observations and five additional comparisons were corroborated. The original raw index and full historical parse were unavailable. A disposable-copy diff refreshed the index. An independent copy stayed unchanged. Grader endpoints matched.

Supplemental grade `legacy-008` ended with exit code 1 before producing any
public or private grade artifact; its review input and skill endpoint check
passed. It has no semantic score and remains a failed grading attempt.

**Grader isolation deviation.** The parent process read event-type/count
metadata from the protected log for supplemental job `legacy-007`, outside the
public-only boundary. No event bodies, judgments, findings, report text or
semantic score were read or used. Quarantine the entire job, including its
public grade: do not inspect or include any of its outputs in analysis. The
deviation and disposition are recorded in the
[audit receipt](benchmark/ASTRA63_ISOLATION_DEVIATION.md); the frozen
assignment remains unchanged. During recovery the parent also displayed
top-level queue metadata containing the excluded status and ran a filename
search outside the designated paths. No quarantined grade was opened.
The exclusion stands. See the audit receipt for details.

### Separate retries

[One separate retry per missing return](benchmark/ASTRA63_RETRY.md) was registered in `184b7ef` after the failure of `new-006` and before the first new-report grade. The registration excludes every returned grade and the quarantined job. The original attempts and their paired counts stay fixed. The separate review for `new-006` returned in 1,939.25 seconds with four completions and closes. Its input and skill inventories matched.

| ID | Case, repeat | Arm | Registered | Evidence | Extra | Unsupported | Unresolved | Review endpoints |
|---|---|---|---:|---:|---:|---:|---:|---|
| `retry-legacy-008` | Sol 02 / 1 | v3 | - | - | 7 | 0 | 0 | match |
| `retry-new-006` | 01 / 2 | v3 | 7/7 | 28/28 | 12 | 0 | 0 | match |

The second grade of existing report 008 has no comparator. Its upstream counterpart 007 remains quarantined. On the same second case-01 input, upstream 005 scored 7/7 and 28/28. The separate v3 retry scored 7/7 and 28/28. This comparison depends on an earlier missing report. It adds no original pair or independent sample.

**`retry-legacy-008`** Seven additional causes were supported, six confirmed and one narrowed. Two involved contract qualifications. One open question and one informational note were outside the findings. No negative control was challenged. Four reports and closes. The primary accounted for 54 paths and 12 requirements. The assessment was read before solution release. The Design packet retained an implementation detail and test context that limit independence. Two outputs were redirected outside the assigned scratch area. Recorded input and skill inventories matched. Ten retry events and five metadata fallback warnings limit attribution. The auxiliary copy had different file permissions and raw index metadata. Its staged entries agreed. 1/1 baseline, 41/41 ordinary and 24/24 semantic checks passed, including ten controls. Seven focused groups were checked. The grader inspected existence and size of the two external outputs without reading them or relying on those checks for scoring. Private inspection excerpts remain restricted. The grader corrected a test grouping check and a citation range. Endpoints matched.

**`retry-new-006`** Twenty supported actionable findings covered 19 causes. One additional trigger shared a counted cause. Two further risks rely on inferred contracts. Of the 22 observations, 21 concern new operations and one concerns newly exposed behaviour. No negative control was challenged. Four reviewers returned and closed in one round. The primary covered the complete patch, 54 paths and 12 requirements, conducted independent checks and kept a disposition ledger. The same reviewer received the solution after the primary read the Design assessment. A separate terminal status for stage A is unverified. Comparable inventories, active index, staged entries and refs matched. Two rejected commands, a denied scratch access, metadata warnings and incomplete intermediate records limit visibility. Full context independence cannot be verified. 1/1 baseline and 41/41 candidate. Ten controls passed and 14 discriminating checks failed as expected with no errors. The grader reproduced 37 candidate and six baseline observations. An initial baseline probe used a candidate-only interface. Separate baseline checks and source comparison bounded attribution. The protocol freeze has no separate independent trust anchor. Grading endpoints matched.

**Local test environment.** Two diagnostic replays located a Python version
mismatch after an initial 61/62 result. The parent was 3.12.16 and the public
fixture's `python3` resolved to 3.9.6. A temporary process-local `python3` path
pointing to 3.12.16 restored 62/62 with zero skips. No assertion, candidate,
user-wide setting or installed plugin changed.

### Execution status and reproducibility

| Work | Completed | Incomplete or not yet run |
|---|---:|---|
| Registered discovery/decision/control sessions | 6/16 original attempts returned reports | 10 original attempts incomplete. All six returned original reports are independently graded, including upstream Sol integration-candidate at 6/6 roots, 24/24 evidence points, 0/6 controls and two additional roots. Two earlier exact-input retries yielded one report with index-only preservation failure and one stream failure. In the eight-task queue, task 1 failed after an index change, task 2 returned an Astra focused report (6/6; index-only change), task 3 returned a Sol focused report (6/6; index-only change), task 4 failed after 167.66 seconds with unchanged input, task 5 returned an upstream-Astra integration-control report with two confirmed roots and zero product false positives (no registered denominator; `.git/index` changed), task 6 ended after 3002.55 seconds on HTTP 429 with no report and unchanged input, task 7 returned an upstream-Sol integration-control report after 2214.86 seconds (three distinct roots reproduced, zero product false positives, no registered denominator; `.git/index` changed), and task 8 returned an enhanced-Sol integration-control report after 4081.55 seconds (four distinct roots, zero invalid promoted findings; 115 input and 7 skill entries verified unchanged). |
| Original registered held-out sessions | 0/16 | Not started; invalidated for blind validation by the isolation incident above. Keep old artifacts only for audit. A separate clean-room replacement has been authored, independently validated and prepared below. |
| Original 32-session plan (superseded) | 6 reports from 16 non-held-out original attempts; all six independently graded | Ten of those 16 attempts were incomplete. The six returned reports include the original upstream-Sol integration candidate at 6/6 roots, 24/24 evidence points, zero control false positives and two additional confirmed roots. All 16 original held-out sessions were canceled before launch. There is no valid combined 32-session denominator; retries remain separate attempts. |
| Separate enhanced-v2 revision checks | 4/4 reports returned; 3 strictly graded | The Astra candidate workflow was incomplete and its findings were not independently scored. The other three runs were graded from their exact run directories. No oracle-based recall denominator is available. |
| v3 allowlisted deterministic suite, Python 3.12.16 | 62/62, zero skips | Excludes the invalidated holdout ground-truth test and private grader modules; tests public fixture semantics, isolation and tools, not model-review quality. Includes raw-index-vs-status, refs drift, alternate-index path and byte checks, detached/unborn/malformed HEAD cases, and same-commit symbolic-ref chain changes. |
| v3 snapshot portability and skill structure | 37/37 on Python 3.9.6; official skill-creator validator passed | The full fixture suite is not claimed to support Python 3.9. Official validation checks structure, not review decisions. |
| Enhanced-v3 forward-check | 8/8 reports returned; 8/8 strict grades returned | Seven have terminal runner records. The seventh report's runner stopped before recording exit and after-inventory; its original metadata is retained with a separate recovery receipt. Three of the seven terminal runs changed only `.git/index`. The first six grades support retained actionable cores with the qualifications above; index preservation fails in both the v3/Astra and v2/Sol candidate runs. The third grader disclosed an exact-run scope deviation. The fourth supports recorded completion and endpoint preservation, with limited-export and child-internal visibility qualifications. Both Astra control grades are partial, with the v3 Design A/B order now supported but export/isolation/adjudication limits retained. The seventh supports six retained findings and recorded four-perspective/Design ordering, while preserving the missing run-exit/after-inventory limit and a narrower13/6 ordinary replay. The eighth supports five findings and recorded perspective/Design completion, with accurate index-failure disclosure, a verified limited export and all 33 ordinary tests after retained setup failures. Its raw-index preservation still fails; paired Sol ordinary subsets differ. All eight are known-case checks, not blind recall samples. |
| Clean-room replacement qualification | Authoring and independent validation complete; 16/16 inputs prepared | Two 54-file cases, 1,285 meaningful lines each, with seven validated registered roots and ten correct-behavior boundaries. All 411 ordinary tests passed across 11 primary suites; 240 semantic observations completed without execution errors; 7/7 isolated repairs and 10/10 grader self-checks passed. This validates the fixture and scoring facilities, not reviewer performance. |
| Original clean-room model series | 12/16 reports, 11 successful runner exits, 5 original grades, 2 completed pairs | Missing reports for 004, 014, 015 and 016. Report 013 lacks an exit and end inventory. See the [per-attempt results](benchmark/results/CLEANROOM_V3_PUBLIC.json). |
| Astra 6.3 comparison | 8/8 reviews ended, 7 reports, 6 verified grades, 2 complete pairs | [Per-attempt records](benchmark/results/ASTRA63_PUBLIC.json). No report in `new-006`. Raw index changes in `new-001`, `new-005`, `new-007`. Two incomplete child closure records. |
| Supplemental grading by Astra 6.3 | 5/7 verified grades, 2 complete pairs | `legacy-007` quarantined, `legacy-008` failed. The [separate retries](#separate-retries) do not change these counts. |

The eight earlier overlapping runtime attempts remain additional infrastructure
records, not extra samples. Ten exact-input retry snapshots were verified; the
first two are complete (one report with an index-only change, one upstream
stream failure), and the eight-task follow-up queue has completed sequentially.
The first task failed by stream disconnect after an index change; the second
returned the enhanced-Astra focused report, independently scored 6/6, with an
index-only preservation failure and an overclaimed “repository unchanged”
statement. The third returned an upstream-Sol focused report, independently
scored 6/6, with the same index-only change. The fourth failed after
167.66 seconds with unchanged input. The fifth returned an upstream-Astra
integration-control report; independent review confirmed two distinct roots
and zero product false positives, with no registered denominator. The report
misattributes one requirement quote and overclaims preservation; its only
recorded input change is `.git/index`. The sixth, enhanced-Astra
integration-control, ended after 3002.55 seconds on HTTP 429 with no final
report and unchanged input. The seventh returned an upstream-Sol
integration-control report after 2214.86 seconds; its strict independent grade
confirmed all three distinct reported roots, found no product false positives,
and assigned no recall denominator; `.git/index` changed, so exact preservation
failed. The eighth, enhanced-Sol integration control, returned a report after
4081.55 seconds; independent grading confirmed four distinct roots, including
one unmet requirement in unchanged code, with no invalid promoted finding.
Its input and skill snapshots were independently verified unchanged. HTTP 429,
service overload, stream disconnects
and missing final reports are not counted as zero-finding successes. Keep
retries separate from repetitions and preserve the original result rather than
selecting the highest-scoring run. Context compaction continues the same
assignment. Total declared concurrency remains five, including the calling
agent.

The portable budget audit passed all 34 reproduction cases (20 candidate,
14 base), with zero permission skips, on both original and format-revised
fixtures. An independent audit and primary replay support the finding; the
portable script was also rerun by the primary author against both versions.
All 106 source/Git files remained unchanged. Fourteen portability checks passed.
The simulated root branch passes 25 and skips nine permission cases; actual
Linux/root and Python 3.11 execution of this supplemental script remain untested.
These assertions establish the observed defective behavior, not a product fix,
and do not change the seven-root registered denominator.

Deterministic CI at `c3e3060` (skill frozen at `6a661fe`, with evaluation records and separate mechanism probes)
passed frontmatter and behavioural checks. CI does
not run the model matrix. Reproduce the suite from `tests/code-review/README.md`
and the supplemental audit from
`benchmark/runtime/SUPPLEMENTARY_FINDINGS.md`. Methods and grading remain in
`benchmark/PROTOCOL.md` and `benchmark/GRADING.md`. Full model reports, partial
attempts, coordinator traces and original hashes are retained locally; this
repository checkpoint is a summary, not a claim that all raw model traces are
published here.

### Remaining release gates

- Review the preservation and handoff results alongside the added review time,
  small sample, earlier interruptions, isolation limits and separate retries.
- Keep the invalidated holdout excluded. Any broader performance claim needs
  new independent cases. Keep each registered version and denominator fixed.
- Obtain human review before merging or replacing the installed plugin.

The fork PR remains a draft. The installed skill has not been replaced with v4.
