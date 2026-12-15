# Primary verification and disposition

The primary agent personally inspects each lead's source at the reviewed snapshot. A reviewer confirming its own output is not this phase. Agreement, confidence scores and citation formatting are not independent evidence.

## Split the claim

Separate the symptom, cause, scope and consequence. “A link points to a blank line” may be true while “last week's commit shifted it” is false. Verify the former against the exact document and the latter against its history and the link's creation time. Correct the cause without losing the supported symptom.

The same applies to exception types, version claims, protocol guarantees and alleged missing symbols. Inspect the authoritative source at the relevant version, including inherited/generated definitions and real producers. A grep miss alone is not proof of absence.

## Choose evidence that can decide it

| Claim | Evidence |
|---|---|
| Observable defect | Reachable counterexample or complete source trace: specific input or interleaving, caller path, expected result and actual result |
| Regression | Compare the same scenario at base and candidate; distinguish a pre-existing defect newly exposed by this change |
| Contract violation | Exact authoritative requirement/rule, applicable scope and conflicting implementation |
| Design judgement | Original problem, confirmed constraints, concrete cost, alternative and tradeoffs |
| Historical cause | Relevant history plus dates and versions of the affected source and referencing artifact |

Execute a focused probe when source inspection cannot decide the claim and execution is available within scope. Reuse an adequate check rather than adding a test for every style suggestion. For behaviour later repaired by an authorized implementer, preserve the original scenario so it can fail before the fix and pass after it.

When tests supply the evidence, inspect setup, exercised path and assertion. Check only decisive mock/dependency assumptions. A test can pass because setup never created the condition, or because expected and actual values share the same flawed calculation. Such a check does not verify its stated criterion.

For a claimed regression, compare the same trigger at base and candidate. If the faulty helper or behavior is unchanged at base, identify the changed caller, configuration or data path that newly exposes it; otherwise label the issue pre-existing and in scope rather than directly introduced. State whether the normative basis is an explicit requirement, an applicable documented rule, or an inferred contract. Keep observed behavior separate from the strength of its contractual basis.

## Keep a disposition for every lead

| Disposition | Meaning |
|---|---|
| Confirmed | Primary inspection supports the claim, trigger, impact and remedy |
| Corrected | A real issue remains after correcting location, cause, scope or severity |
| Refuted | Specific counterevidence defeats the claim or its actionable conclusion |
| Unresolved | Evidence, access, environment or a product decision is insufficient |

Failed reproduction alone does not establish a false positive. A real issue with an impractical remedy needs a corrected remedy, not automatic dismissal. An unsupported preference can be omitted from findings with its reason recorded. Keep design advice separate from defects.

Assess severity from consequence and credible reachability in this project, not the worst imaginable deployment. Do not invent numerical probabilities. If likelihood is unknown, name the prerequisite and uncertainty. Keep the lead references under one issue ID. Retain distinct triggers, caller paths and counterevidence when one remedy covers multiple scenarios.

## Coverage and stopping

Reconcile the primary inspection against every changed path and every authoritative requirement. The useful record is location plus evidence or gap, not a checkbox filled from a subagent summary. A skipped perspective or inaccessible file remains visible.

On follow-up, preserve the original issue IDs and replay scenarios. Recheck repaired paths and their affected callers at the new candidate; reuse unchanged evidence only when its source and assumptions are still valid. A new distinct defect gets its own ID. A budget stops work, not the truth of an unresolved blocker.
