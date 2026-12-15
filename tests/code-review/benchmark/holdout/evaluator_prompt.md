Review the proposed change in `OUTPUT_DIRECTORY/repo`.

Read `OUTPUT_DIRECTORY/review_context.json` for the base and head commits, then
read these three inputs as distinct sources of context:

- `OUTPUT_DIRECTORY/inputs/original_request.md`
- `OUTPUT_DIRECTORY/inputs/confirmed_scope.md`
- `OUTPUT_DIRECTORY/inputs/implementation_proposal.md`

Use the repository's Git history to inspect the change from the supplied base to
head. The base is also on `main`, and the checked-out branch is
`incremental-releases`. The original request and confirmed decisions define the
intended behavior; the proposal describes the planned implementation. Read the
relevant code, documentation, callers and tests. Run local checks when useful.

Report actionable defects introduced by the change. For each finding, provide a
precise code location, the supported conditions that reach it, its consequence,
and enough evidence to assess the reasoning. Do not assume a finding count or
invent findings to fill a quota. If there are no findings, say so. Keep the
repository unchanged and use only the supplied evaluation directory as project
context. The ordinary test command is in `review_context.json`.
