# Clean-room replacement holdout preregistration

Registered after code freeze 6a661fe and before receiving the replacement fixture's public receipt or any private content. This matrix replaces only the invalidated original holdout; it does not restore or reuse it, expand old scores, or convert retries into new samples.

## Skill arms and cells

- Upstream baseline: 9169c92c5e536f285f006f878095963b4afc675e. SKILL.md SHA-256 034f9ad06a221478f76139f907727782a4f30514142838136761c7b5446bb06d.
- Enhanced-v3: frozen code 6a661fe. SKILL.md SHA-256 a834fb16217f10ff67ed816bb7a56e6f671fcccfca99f5be3c5408e3f6e8f50f, freeze_review.py SHA-256 2261eb04443ab08a43b67be58202c956425531e68a9ce3ee122eac6a59330f1a.
- Two neutral public input variants, requested models gpt-6-astra and gpt-6.1-sol, two skill arms, two repetitions: 16 coordinator sessions. The repetition is a fresh context on identical source, not a new independent fixture/root.
- The oracle, hidden checks, reference repairs and full scoring manifest must be frozen and validated before launch. The parent receives only public aggregate receipt, public neutral cases and protocol; a different fresh-context private validator may inspect the sealed artifacts but must return aggregate results only. Freeze both validation and oracle digests before any model result.
- The fixture builder and private validator never review the skill or see model outputs. Evaluators receive only their selected public Git repository, skill export, neutral prompt, and authorized artifact directory. Different candidate versions must not leak through refs, reflogs or unreachable objects. All preparer copies use explicit allowlists, no discovery of private trees.

## Execution

Run serialized with one coordinator, at most two child reviewers and two reserved slots (calling main and at most one builder/validator/grader), for total five. Every reviewer leaf is a fresh context, inherits its coordinator's requested model, and must not nest agents. Automatic compaction continues the same assignment and never creates a new counted round. No network or real credentials. Only disposable artifact-local probes are permitted; no candidate repair, global setting change, commits, push or installation.

All cells use the same semantically neutral review task and execution authorization. Normalize only per-run root paths when comparing prompts. Each variant's source inventory is equal across arms/models/repetitions. Store full input/skill/prompt hashes, CLI command and model argument, runner hash, source before/after and outcome. CLI arguments are not independent proof of backend identity. Keep chronological deterministic task order; no cherry-picking by early outcome. This is not an equal-token or wall-clock-cost comparison.

## Grading and registered outcomes

Grade every returned report independently from the exact run, with a fresh grader that may receive the sealed private rubric only after that run returns. Parent and other evaluators do not receive the oracle. Ordinary tests, hidden semantic checks and relevant non-sensitive probes execute only in disposable copies. Claims require exact source, reachable trigger, consequence and authoritative explicit or accurately labeled inferred contract. Compare baseline history before assigning regression attribution. Group distinct schedules by real root; additional genuine findings remain separate from registered roots.

For each prevalidated defect root use four independent evidence points: responsible operation/contract, concrete reachable trigger, observable consequence, exact source plus applicable requirement/contract. Count root recall only where cause and consequence are identified. Report per-root points, negative-case false positives, additional findings, refuted/unresolved claims and advisory preferences separately. A clean-control case earns no invented defect points. A clearly optional suggestion is not a retained defect; unresolved must-fix claims must remain visible and prevent perfect-precision claims.

Workflow assessment follows the same semantic properties as the public exact-run protocol: candidate identity, coverage, fresh-context dispatch, completion, problem-first Design separation, primary adjudication, contract/regression attribution, scope/stopping and truthful integrity statements. The upstream skill is assessed against its actual obligations; absence of additional v3 perspectives is not an upstream violation. Normal child closure is considered when later state queries return not_found. Leaf-internal tool behavior may be unavailable even if the coordinator received a report.

Score run-level file bytes/modes/links, raw index, HEAD and refs preservation separately from snapshot integrity, git status or parsed staged semantics. Preserve before/after records and distinguish later drift from run mutation. Passing tests, a report file or exit zero does not certify workflow completion or correctness.

## Failure and stopping rules

Keep every service overload, HTTP429, transport loss, canceled/incomplete review, missing report and failed grader attempt. Infrastructure failures are not zero-finding successes and have no invented semantic score. A retry uses the exact same inputs/skill/prompt in a new run root and is reported beside the original attempt; do not select a best score. A source-changing run retains its finding validity assessment and separate preservation failure.

Do not revise either frozen arm based on this holdout or on early model results. A necessary material revision produces a new arm and separate protocol; once the main author sees private semantic outcomes, this fixture no longer provides blind evidence for author-guided revisions. If private content reaches the main author before completion, record contamination and restrict all claims accordingly.

Complete reports receive the registered outcomes; interrupted traces receive no finding credit absent a final retained report. Report all16 cells, missing cells, individual repetitions and model pairs. Do not pool repetitions as new independent defects or make population/general production accuracy claims from one synthetic family. Observed procedural improvements and detection improvements are separate conclusions. No merge, publication to upstream, plugin installation/replacement or automatic update follows from scores; user review remains required.
