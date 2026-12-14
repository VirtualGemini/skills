## What it does

`code-review` checks a fixed candidate against its requirements, repository standards, runtime behaviour and original problem. Independent [subagents](https://www.aihero.dev/ai-coding-dictionary/subagent) supply leads; the primary agent personally verifies each final finding and accounts for the complete diff.

This fork extends the upstream Standards and Spec review with Behaviour and problem-first Design. The report keeps those perspectives identifiable, but a defect appearing in several perspectives is counted once. Agreement is not evidence.

## When to reach for it

Type `/code-review`, or the agent reaches for it when you ask to review a branch, PR, staged changes or working tree. In a plugin installation, the qualified name is `mattpocock-skills:code-review`.

| Situation | Review scope |
|---|---|
| A PR or branch is ready for inspection | Committed candidate against its merge-base |
| You want to review exactly what is staged | HEAD against the index |
| You want to inspect edits after staging | Index against the working copies |
| You want all current work since a base | Committed, staged, unstaged and non-ignored new files |

A supplied issue, local specification or confirmed conversation is enough. An issue-tracker installation is not a prerequisite. Missing or ambiguous inputs are reported rather than inferred from the implementation.

## The perspectives

| Perspective | What it establishes |
|---|---|
| Standards | Applicable documented rules, with concrete maintenance costs for advisory smells |
| Spec | Each confirmed requirement's implementation and actual supporting evidence |
| Behaviour | Observable outcomes through real values, event ordering, restart, failure and boundaries |
| Design | Whether the approach solves the original problem within confirmed constraints |

Design first sees only the problem and base source. The primary reads the failure flow, success test and proposed approach before sharing the change. A completion notice alone leaves the independent assessment unverified. This makes it possible to spot a server-side dashboard that cannot observe a client failure, even when the dashboard faithfully implements its specification.

The primary agent distinguishes confirmed defects, corrected findings, refuted claims and unresolved evidence. A failed reproduction alone does not disprove a report. A mock that disagrees with the real dependency cannot certify the behaviour it replaces.

Before finalizing, it reconciles each applicable perspective and both Design stages against available completion evidence. It keeps snapshot integrity separate from source preservation, including raw Git index bytes, and labels inferred contracts and pre-existing behavior exposed by a changed path.

## Common questions

**Will it edit my code or keep creating reviewers?**

Reviewers return reports and leave the candidate unchanged. Each applicable perspective gets one fresh context, with explicit instructions to perform its work directly. Read-only and no-delegation tools are preferred where available; wording alone cannot enforce permissions. The primary inspects the full change while reviewers work. It reuses verified traces across overlapping claims. Capacity limits can serialize independent reviewers. If independent contexts are unavailable, the report states that limitation.

**Does it review uncommitted changes?**

Yes, when requested. It separates staged, unstaged and combined work so a branch review does not quietly include unrelated local edits. New files are captured by content. The helper does not stage, stash or commit anything in the source repository.

**What if the source changes while review runs?**

Reviewers inspect frozen base and candidate files. The helper detects differences across capture reads and aborts on detected movement; it does not lock the filesystem. Later source edits do not change the frozen input. A follow-up report identifies affected evidence before applying earlier conclusions to a new candidate.

The review starts with capture because a preliminary diff can refresh the Git index. `--check` verifies the packet. `--check-source` also checks `HEAD`, refs, the active index path, raw bytes and recorded permissions. Older snapshots lack permission evidence. Working files and ignored documents need their own comparison. A clean status alone cannot establish preservation.

**Can a green suite still miss a defect?**

Yes. The review checks which criterion a test actually exercises, whether setup reached that case, and whether a decisive substitute matches the dependency contract. It uses focused probes or concrete source traces for missing scenarios. Execution and static reasoning are labelled separately.

**What happens to standards stored through an external symlink?**

An ignored standards link can be frozen as a separate document. A link present in either selected source tree remains part of the change, including its original target and mode. The helper rejects links that escape the exported tree; supplying the same document as context does not bypass that boundary. The review can use a limited packet with the pinned diff, original link metadata and frozen document, and disclose that the full source snapshot was unavailable.

**Does every finding require a new test?**

No. Behavioural findings need a reachable counterexample or decisive trace; contractual findings need the applicable rule and violating code; design judgements need supported costs and tradeoffs. If an authorized repair follows, preserve the original failure scenario for regression verification. Formatting or preference alone does not justify speculative tests.

**Will it repeat broad review until no suggestions remain?**

One invocation returns one broad review. Repairs are a separate authorization. Follow-up review checks original failures, repairs and affected callers, expanding only for new evidence or material scope changes. A round limit or repeated blocker produces an incomplete handoff, not a pass. Advisory preferences do not force another review cycle.

**Does this change the rest of the skill library?**

Other skills retain their upstream implementation and invocation names. Their own commit, repair and closeout policies have not been rewritten. This page describes the enhanced review itself; an unchanged router may still summarize the upstream two perspectives. Review does not certify human acceptance or grant publication permission.

**How will fork updates preserve this enhancement?**

Keep the enhancement and its tests in the fork's version history. Reconcile upstream changes in a branch, run the snapshot suite and blind behavioural evaluations, and inspect the resulting diff before updating an installation. Editing a managed cache is not the maintained source. This development change does not install or activate itself.

## It's working if

- Your report names the exact scope and does not silently omit staged or new files.
- Findings explain a realistic trigger, observable consequence, source location and feasible remedy.
- A partly wrong claim keeps its supported part and corrects its unsupported cause.
- You can follow each issue ID to its actual inputs, caller path, evidence and relevant counterexamples, even when several reviewers describe it.
- The report distinguishes executed tests, static traces, design advice and unresolved evidence.
- Every changed path and confirmed requirement has inspection evidence or a visible gap.
- Each applicable review perspective and Design stage is explicitly marked complete, incomplete, skipped or unverified.
- Preservation claims distinguish the frozen packet from the source checkout and match the recorded byte-level evidence.
- Fix verification replays the original scenario without restarting unrelated broad review.

## Where it fits

This remains a standalone review and the review step reached by [implement](https://aihero.dev/skills-implement) and [implement-spec](https://aihero.dev/skills-implement-spec). [tdd](https://aihero.dev/skills-tdd) can preserve a confirmed behavioural failure when a repair is authorized. [ask-matt](https://aihero.dev/skills-ask-matt) remains the upstream router; this fork changes only the review skill and its supporting material.
