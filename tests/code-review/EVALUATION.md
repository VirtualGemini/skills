# Evaluation record, 2026-12-08

The original paired trial below describes commit `1bcbe37`. The larger
multi-model evaluation registered in `benchmark/PROTOCOL.md` is still in
progress. Its interim record is at the end of this document; do not read the
small trial as completion or certification of the larger matrix.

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
- Enhanced `SKILL.md` SHA-256:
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
the held-out matrix must complete before a final quality conclusion. The held-out
answers remain excluded from the skill author and reviewer inputs until its
reviews finish. No merge or installation is authorized by this interim record.
