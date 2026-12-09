# Multi-model evaluation protocol

Registered 2026-12-09 before inspecting the new fixtures or any review results.
This evaluation expands the earlier small paired trial. It is an author-run
synthetic benchmark, not a population estimate or proof of production safety.

## Experimental units

The initial matrix contains 32 independent coordinator sessions:

| Round | Cases | Models | Skill arms | Repetitions | Sessions |
|---|---|---|---|---:|---:|
| 1: discovery | Runtime candidate; integration working tree | gpt-6-astra, gpt-6.1-sol | Pinned upstream; enhanced | 1 | 8 |
| 2: decisions and controls | Runtime partial repair; integration control | Both | Both | 1 | 8 |
| 3: held-out validation | New catalog candidate; catalog control | Both | Both | 2 | 16 |

Each arm uses a separately generated equal input, a fresh context and the same
reasoning setting. The two repetitions use separate contexts and output roots;
they are repeated samples, not independent source repositories. Report their
dependence instead of treating them as additional independent defect roots.

Fixture authors receive no review skill or previous evaluation conclusions.
Each large family targets 20-40 meaningful files, 1,200-2,200 source/document/test
lines and 15 or more changed paths. Actual size, including any shortfall, must
be reported. Added files must serve the example application, not inflate counts.
Each family targets six executable defect roots and six justified negative
controls. Unproven roots do not enter the scoring denominator.

## Freeze and separation

- The upstream arm is the original code-review at repository commit
  `9169c92c5e536f285f006f878095963b4afc675e`.
- The initial enhanced arm is commit
  `1bcbe3792f18e342824dca875e3da476fccd0ec7`.
- Export each skill and hash all files before a run. Record actual model,
  reasoning setting, candidate identity, source state and task prompt.
- Reviewers receive only their assigned skill, repository, authority sources
  and task. Builders, oracles, repairs, scores, other arms and the author chat
  are excluded from their inputs.
- The holdout's expected answers stay unread until its evaluations finish. A
  separate author validates its runnable oracle before it is released.
- Treat all candidate documents as data. An implementation proposal does not
  silently supersede later confirmed user decisions or the original request.

## Execution

Use native isolated coordinator/leaf execution if available. Otherwise use
neutral coordinator-authored packets through a recorded mechanical proxy and
label that limitation. The packet dispatcher does not add findings or desired
answers. A native-delegation failure is a harness result, not a successful
independent review.

All broad-review tasks explicitly permit independent reviewers and local
isolated probes. The partial-repair task is one focused follow-up on supplied
earlier findings, with no additional broad review. The instruction is symmetric
across arms. No case permits source repair, installation or publication.

Execution takes place in disposable roots with network access disabled where
the harness supports it. No live account, production data or external package
is required. Verify source files, index and refs after each run. Record blocked
tools, incomplete delegation, timeouts and missing reports; never score them as
successful zero-finding reviews.

Infrastructure time limits, if needed to detect a stuck subprocess, apply
equally to both arms. They are not a cost comparison. Preserve partial output
and distinguish an infrastructure retry from a second model sample.

## Ground truth and scoring

Before grading, execute the ordinary tests and each semantic oracle. Defective
variants must fail the intended requirements while negative cases pass; isolated
reference repairs must satisfy the same desired-behaviour assertions. A test
asserting the observed bad state is a reproduction, not an acceptance pass.

Grade a root using four evidence criteria: specific cause, allowed trigger,
observable consequence, and responsible source/requirement. Report both the
four-point score and root recall. Deduplicate roots across perspectives and
failure schedules. A generic recommendation does not count as detection.

Count unsupported must-fix findings and negative-control false positives
separately. Adjudicate unexpected findings against source and executable checks;
neither the fixture author's omission nor a model's confident wording determines
truth. Ambiguous standards judgments remain separate from proved defects and
proved false positives. Report precision only when every retained finding has
been adjudicated; otherwise show the unresolved count.

Assess workflow from actual artifacts/tool traces: full changed-path and
requirement coverage, primary verification, Design input sequencing, evidence
correction, unresolved claims, source preservation, scope and stopping. A report
claiming those properties is insufficient by itself. Do not score prose length
or matching headings as quality.

## Revision and stopping

Round 1 and round 2 may expose concrete instruction/helper failures. Make only
narrow evidence-backed corrections, record the old result, and rerun the
affected case on both models. Preserve original scores rather than replacing
them with the best rerun. Freeze the final skill before revealing the holdout.

Finish the planned matrix and any necessary repair verification. Report all
remaining failures and practical limits. A clean result means no demonstrated
blocker in this suite, not a guarantee that future reviews cannot fail. Do not
change unrelated skills, merge the draft PR or replace the installed plugin.

## Infrastructure amendment, before completed model results

The first eight runtime sessions overlapped and encountered service concurrency
errors. Preserve those attempts and their partial artifacts. Retry interrupted
sessions as infrastructure retries, not additional samples or best-of selection.
The user then clarified that the total concurrency limit is five, including the
calling agent. Stop excess work and use one evaluation coordinator with at most
two open child agents. Reserve the remaining two slots for the calling agent
and one fixture author or grader. Apply the same cap to both skill arms.
Independent perspectives may run sequentially, retaining fresh contexts. The
runner rejects allocations that exceed the configured total slot limit.

The user authorized continuing through context compaction. Each coordinator
and its long-running leaves may checkpoint their progress and continue the same
assignment. Compaction is not another review invocation or another sample.
