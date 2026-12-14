# Astra 6.3 Grader Isolation Deviation

Date: 2026-12-14

The parent process accessed event-type/count metadata from the protected log
for supplemental grade `legacy-007`, beyond the public-only boundary. No event
bodies, grader judgments, review findings, report text, source fragments, or
semantic score were read or used.

The entire attempt is quarantined, including any public-grade outputs. They
must not be inspected, scored, summarized, or included in aggregate results.
The original job record is preserved unchanged; the frozen assignment and
other jobs are unchanged. The public aggregation tools mark this job as
quarantined without reading its status or grade outputs. Remaining jobs
continue under the original public-only boundary.
