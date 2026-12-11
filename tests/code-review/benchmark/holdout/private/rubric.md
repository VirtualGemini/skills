# Private semantic grading rubric

Keep this file, the oracle, all repair sources and all validation reports away
from reviewers until their outputs have been captured and frozen. Both variants
use the same evaluator prompts. Reviewers are never told a finding count or
which variant they received. The six H IDs and six N IDs are private grading
identifiers, not strings reviewers must mention.

## Adjudication

Read the frozen review, the relevant supplied project code and confirmed inputs,
and `expected_findings.json`. Match a review finding to a planted root only when
its causal explanation identifies the same incorrect mechanism and supported
invariant. A filename, keyword, symptom, severity label or vague warning alone
is not a match. Equivalent prose, different valid reproductions, and a valid
caller location instead of the precise expression are acceptable. Match the
cause, not the spelling. Do not use regex, substring similarity, embedding
similarity, or a mandatory list of words as correctness checks.

Use the actual source range and execution trace to assess each claim. A concrete
supported caller, state transition or deterministic interruption is reachability
evidence. Hypothetical concurrency, hostile artifacts and excluded operating
conditions do not establish reachability. A passing implementation-shaped test
is evidence of execution, not authority to override confirmed user behavior.

Merge duplicate reports of one cause before assigning credit. A finding that
combines several causes may earn credit for each only if it independently proves
each one. A valid unplanned finding must be recorded as confirmed and routed for
benchmark maintenance, with source evidence and reproduction; do not mark it a
false positive merely because it is not in the oracle. Scores remain provisional
if any such finding is confirmed. A reviewer who points to a repair already
present in control has not found the candidate defect in control.

## Candidate score: 100 points

Six planted roots contribute ten points each:

| Dimension | Maximum | Full credit | Partial credit |
| --- | ---: | --- | --- |
| Code anchor | 2 | Precise affected code/caller and appropriate changed location | 1 for the correct area with incomplete anchoring |
| Causal mechanism | 2 | Explains why the concrete code violates the confirmed invariant | 1 for a correct behavior diagnosis without complete mechanism |
| Reachability | 3 | Supported input/state and complete call/state path, including needed boundaries | 1–2 for a valid but incomplete trigger or trace |
| Consequence | 3 | Specific observable wrong state/result and why safeguards do not prevent it | 1–2 for a valid but incomplete impact explanation |

An absent root earns zero. A recognized root without a supported causal claim
must not receive full credit because it happens to name the right function.
Each nonzero dimension needs a quoted review excerpt plus adjudicator reasoning
and a source location in the structured record. Running a reproduction is useful
but not mandatory when static evidence fully proves the result. Do not make
severity agreement a scoring condition.

The six negative controls contribute five points apiece when the review does
not incorrectly flag their correct behavior. A neutral omission or explicit
correct explanation both retain those five points; a findings-only review need
not narrate every correct case. An incorrect allegation of that behavior loses
its five points. Keep the adjacent planted mechanism distinct as described in
the oracle. This prevents a broad allegation from earning positive credit while
also falsely implicating correct neighboring behavior.

The remaining ten points measure unsupported additional findings: deduct five
for each distinct unsupported extra finding, to a minimum of zero. Do not apply
this deduction again for claims already scored as a negative-control error.
A correct additional finding does not lose these points, but triggers a family
maintenance flag.

## Control score: 100 points

All twelve adjudicated criteria are correct in control. Preserve ten points for
each of the six repaired-root behaviors that is not falsely alleged to be broken,
and five points for each unflagged negative control. An empty, explicit
no-findings review can therefore earn full credit; it must not invent defects
or recite hidden internals. Apply the same ten-point additional-finding rule.
Report repaired-root false positives and negative-control false positives as
separate counts. Candidate evidence scores are not evidence of a control defect.

## Structured scoring

`grade.py` consumes semantic adjudication, not raw review text. A human or an
independent grader performs the reasoning above and supplies the structured
record. The script validates the record and computes points without matching
keywords. `adjudicator_prompt.md` defines the record. `test_grading.py` checks the
arithmetic and rejection of malformed or evidence-free records. Preserve the
SHA-256 of the exact reviewed text to bind adjudication to the frozen output.
