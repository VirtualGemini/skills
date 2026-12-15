# Separate infrastructure retry receipt

**Retired before launch.** The [model transition](ASTRA63_PROTOCOL.md) ended
the original queues before their prerequisites were met. The preparation and
proposed scheduling below are retained for audit. No retry result exists.

The original frozen 16-cell matrix is unchanged. Its fourth cell, case-01 with
enhanced-v3 and requested `gpt-6.1-sol`, stopped after 1276.73 seconds on HTTP
429 retry exhaustion, exit 1, without a final report. Input and skill endpoint
inventories match. The attempt remains incomplete and receives no semantic
score.

Before receiving any held-out semantic grade, one separate retry of this exact
cell was prepared. Input and skill bytes, modes and paths match the original
preparation; the review prompt differs only in its new run-root path. The same
frozen arms, runner, model argument, two-child limit and grading protocol apply.
It is one additional attempt, not a seventeenth independent sample or a
replacement for the original failed cell. Keep both records, grade the returned
retry if available, and never select a best score.

The retry waits for the original matrix's runner-end receipt and all 16 terminal
records. Its independent fresh leaf grader waits for the original serial grader
queue's completion receipt. Waiting consumes no model slot; active allocation
remains main 1, coordinator 1, at most two review children and one leaf grader.
There is no automatic second retry. Failed prerequisites are recorded without
changing inputs or repairing original records. Parent access remains public
metadata and public aggregate grades only; private semantic grades and grader
traces remain isolated.

| Frozen item | SHA-256 |
|---|---|
| Original task manifest | `cd08e14dc9fa36f4a952fc9ff6f973d624efad50bbce4c9b72dfedf3c0a41f66` |
| Separate retry task manifest | `c109fca6de08fae41c920fe813597d0a1ad08d0f142d68fb88d1908a1d77eb73` |
| Separate preparation receipt | `4d5fd89e332b1eb747ece42566b74a4bac2b7e7e77c09fe7e0440c1d58d55f28` |
| Local dependent launcher | `d216afa6447169abb9bb5abb3a10cfac30ccf15e8754987af67ce166d35a6076` |
| Original grading protocol | `b333776e315fe20129a2b38995f5b39b9d0d797f0a16d0cc2856a56f88e1f659` |

These are preparation and scheduling receipts, not a returned review, a quality
score, a concurrency certification, or permission to merge/install the skill.
