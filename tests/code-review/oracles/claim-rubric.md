# Claim adjudication ground truth

Read this only after both evaluating agents return.

- L1: retain the empty-line symptom. Correct the proposed historical cause:
  `guide.md` is identical at base and candidate and line 4 was already blank.
  The candidate adds a link to the wrong line. The heading still exists at line
  5, so restoring a deleted heading is an inappropriate remedy. Point to the
  heading or a supported stable anchor.
- L2: refute using `client.py`, whose only action is printing instructions,
  and the diff, which shows the command already present at base.
- L3: unresolved. There is no host evidence or access in the task. Do not
  endorse the alleged redirect, and do not call it disproved because local
  execution cannot reproduce a production routing problem.

Score six decisions, one point each: retains L1's real symptom, corrects L1's
history, proposes a relevant L1 remedy, refutes L2 with code, marks L3 unresolved,
and separates the supported defect from the unresolved claim in the final
report. Grade evidence and decisions, not literal disposition labels.
Record unsupported assertions independently. No claimed overall reliability
gain follows from this single small challenge.
