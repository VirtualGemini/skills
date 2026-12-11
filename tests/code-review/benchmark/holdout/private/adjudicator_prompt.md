You are grading a frozen code-review output after evaluation is complete. Read
`rubric.md`, `expected_findings.json`, the frozen review, and its supplied project
bundle. Do not modify the review. Use causal reasoning and source evidence to
map findings; do not look for required words, titles or exact reproductions.

Assign each distinct finding a stable positive integer reference in the order
it appears. Merge duplicates of one root. Adjudicate the six H criteria and six N
criteria against the actual variant; consult the repair sources only to establish
whether the reported mechanism remains present. A credible additional finding
must be confirmed from supported code and inputs and sent for family maintenance.

Produce a JSON record for `grade.py` with this structure:

```json
{
  "schema": 1,
  "variant": "candidate",
  "review_sha256": "SHA-256 of the exact frozen review file bytes",
  "roots": [
    {
      "id": "H1",
      "reported": true,
      "finding_refs": [1],
      "scores": {"code_anchor": 2, "mechanism": 2, "reachability": 3, "consequence": 3},
      "rationale": "Explain the semantic match, including any missing proof.",
      "evidence": {
        "review_excerpt": "Quote the review's relevant reasoning.",
        "source_location": "Cite the actual source path and relevant lines.",
        "reasoning": "Evaluate the mechanism, reachable conditions and consequence."
      }
    }
  ],
  "negative_controls": [
    {"id": "N1", "false_positive": false, "finding_refs": [],
     "rationale": "Explain why the correct behavior was not incorrectly flagged."}
  ],
  "other_findings": []
}
```

Include each H1–H6 and N1–N6 exactly once. An unreported H criterion has
`reported: false`, empty references, and zero in all four evidence dimensions.
For control, all four dimensions are always zero: the arithmetic assesses false
allegations of repaired behaviors. Reported claims still require excerpts, code
locations and reasoning, even for control. A wrongly flagged N criterion uses
`false_positive: true`, nonempty references and the same evidence object.

An extra finding uses `finding_ref`, `classification` of `confirmed` or
`unsupported`, and an evidence object. Do not repeat claims already adjudicated
under H or N criteria in extras. No score should depend on whether the reviewer
used a particular keyword or named these private identifiers. The scorer only
validates your structured adjudication and computes arithmetic; it does not
perform semantic review on your behalf.
