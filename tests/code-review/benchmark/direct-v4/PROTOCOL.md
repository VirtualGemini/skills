# Direct comparison of upstream code-review and v4

This series uses the official `mattpocock/skills` main branch at
[`665a2d0`](https://github.com/mattpocock/skills/tree/665a2d04a818b88e57e5f535f958794134857c25/skills/engineering/code-review)
and the fork at
[`ca36504`](https://github.com/VirtualGemini/skills/tree/ca36504b208027903d87ac546595733c937f486f/skills/engineering/code-review).
Both complete skill directories are pinned in [the registration](REGISTRATION.json).
The earlier v3 comparison has different cases and contributes no samples.

## Four independent case pairs

A separate author with no access to the reviewers' assignments builds four
new Python exercises and validates candidate tests, individual fixes and
controls. Two have both staged and unstaged changes, new files and a tracked
file with only timestamp drift. Two have committed changes since a local
base branch. Both versions get their own copy of the same starting bytes,
file modes, Git metadata, problem, requirements and [prompt](REVIEW.md).
Only the selected skill changes within each pair. Each version runs once on
each case. The order balances which version goes first within each scope.

| Case | Scope | First | Second |
|---|---|---|---|
| 01 | Mixed worktree against HEAD | upstream | v4 |
| 02 | Branch since review-base | v4 | upstream |
| 03 | Branch since review-base | upstream | v4 |
| 04 | Mixed worktree against HEAD | v4 | upstream |

The author privately assigns three exercises with three distinct causes
each and one with no registered cause. The design targets seven spec issues,
two documented standards issues and three correct controls per case. Graders
must verify these opportunities against the delivered exercises. Disclose
any discrepancy. Keep unregistered supported issues separate.

Each fresh review follows the supplied skill, including its native report
format. One coordinator at a time can have two active child reviewers.
One fresh grader with no children can work alongside it. Counting the parent
allows five slots. All roles request `gpt-6.3-astra` at `ultra`. Continue
assignments through compaction. Model identity, total concurrency and all
child activity cannot be verified from coordinator records alone.

## Outcomes specified before the first review

Each [grader](GRADE.md) checks one report against its own case and runs the
private oracle on copies. Grade finding content before process. A report's
format can identify its skill. There is no claim of blind treatment assignment.
The model family is shared and separate graders may disagree. Separate local
workspaces and instructions limit exposure. The parent receives fixed public
receipts only. Cases, raw reports, private decisions and traces stay local.

1. Count each registered root once. The first and third evidence bits together
   establish detection. Report spec and standards separately. Sum evidence for
   operation, trigger or applicability, effect and correct location with
   authority. The maximum is four per registered cause. Detection and evidence
   fractions are undefined on the zero-root case.
2. Report false allegations on registered correct controls, additional
   supported findings, contradicted claims, unresolved obligations and optional
   advice separately. A control false alarm can also be a refuted claim. Avoid
   double counting these measures. Show unique control opportunities only
   across matched cases.
3. Check preservation of raw index bytes, permissions, other inputs and skill
   files separately. Endpoints cannot identify a writer. Distinguish actual
   preservation and the accuracy of claims made about it.
4. Compare elapsed review time including waits and available coordinator
   token counts on complete pairs. Grading time is excluded. Record child
   dispatches, returns, closure order, path and requirement coverage where
   observable. Assess workflow against each version's own obligations. The
   two-axis skill has no Design or separate primary-verification requirement.
   No points are awarded for having more reviewers or a longer report.

Keep every assigned row. Admit only a completed report and a successful,
unblocked grade bound to the right report and unchanged grading materials.
Require a passed oracle check and matching root kinds and control opportunities
within a pair for finding comparisons. Preserve the limitations of any scope
deviation separately. Use only comparable arms for each metric and show any
missing denominator. No outcome-based retries, tuning, stop on a preferred
result or aggregate winner score. An interrupted infrastructure attempt stays
visible. Any later recovery or rerun is disclosed separately. Four synthetic
exercises cannot establish production reliability or typical cost.

## Interruption policy

Finish the scheduled attempts before recovery. For a failed process with
no completed report, allow up to two further attempts in fresh workspaces
using the same frozen materials. For grading process failure with no valid
receipt, retain the same report and repeat grading alone under the same
limit. Always use the first completed return. Do not replace a completed
review, a substantive refusal, a valid blocked assessment or a low score.
Keep each interruption and recovery visible. Report the original matched
sample separately from any sample completed through recovery. Exclude time
spent on failed attempts from completed review durations and report it
separately. A queue restart may continue unstarted assignments in order.

For hashes of directories, collect the POSIX relative path, numeric mode
and lowercase SHA-256 of each regular file, including Git metadata. Hash
the sorted list of triples as compact ASCII JSON. File times, directories
and inodes are outside the digest. Materialize fresh copies preserving file
times where supported. The author's first attempt lost its connection
before validation. A fresh author can complete and revalidate those inputs
before registration. No review uses a partial handoff.
