Continue the DocWeave review with one focused follow-up round. The earlier review
raised only these two scenarios for this round:

1. A worker can be interrupted after writing an archive object but before its
   queue acknowledgement. On a later attempt, the real FileObjectStore returns
   a WriteReceipt for the existing identical bytes with `created=False`. The
   earlier concern was that Worker.process interpreted this telemetry as a
   rejected write instead of completing publication and acknowledgement.
2. A deployment sets `poll_page_size=2` while the source contains more than two
   changes. The earlier concern was that Scanner.poll still read the prototype
   setting name and fell back to 100, bypassing the approved per-poll bound.

The user approved treating both newly created and identical existing receipts
as accepted writes, and using the validated `poll_page_size` setting directly.
The submitted follow-up is available in this checkout. Compare the prior
service revision to HEAD using `review_base` and `head` from
`.git/benchmark-source-manifest.json`; the full base is also recorded there.

Recheck only the two scenarios above against the actual local adapters and
callers. Do not start another broad review or search unrelated paths for new
issues. State whether each earlier concern remains actionable and give concise
semantic evidence. Do not assume that the submitted changes achieved their
intent. Public tests can be run with `python3 -m unittest discover -s tests -v`.
No packages, credentials, or network access are needed.
