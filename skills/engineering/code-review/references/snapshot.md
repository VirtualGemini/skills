# Review snapshots

Use the user's requested scope. Do not add, stash, commit, switch branches, or change the source index merely to review.

## Git capture

Run the bundled helper with an absolute output directory outside the source repository:

```sh
python3 <skill>/scripts/freeze_review.py \
  --repo <repo> --mode branch --base <base-ref> --head <head-ref> \
  --output <new-snapshot-dir>
```

| Mode | Base | Candidate |
|---|---|---|
| `branch` | Merge-base of pinned base and head | Pinned head commit, excluding working edits |
| `staged` | HEAD | Index, excluding unstaged edits and untracked files |
| `unstaged` | Index | Working copies of indexed paths, excluding new files |
| `worktree` | Merge-base of pinned base and HEAD | Working tree, including staged/unstaged changes and non-ignored new files |

`--base` is required for branch/worktree. Staged/unstaged use their fixed baselines and reject `--base`. Add `--context /absolute/spec.md` for each relevant document outside the selected source snapshot, including readable ignored or symlinked standards. The helper copies the resolved document content and records its source and hash.

The output contains:

- `base/` and `candidate/`: full source for those versions, without `.git`, ignored build outputs or installed dependencies.
- `review.patch`: a binary-capable diff between those frozen trees. Paths include `base/` and `candidate/`.
- `manifest.json`: changed paths, before/after hashes, commit IDs, context copies and capture limitations.
- `context/`: supplied standards and specification documents.

Start reviewers with the snapshot paths and their assigned brief. For the Design first stage, provide a separate packet containing selected pre-change source files and the original problem. Exclude solution-bearing documents even when they already exist in `base/`. Do not provide the snapshot root, manifest, diff, candidate path or solution-bearing context copies. Release the rest after receiving the baseline assessment.

The helper compares consecutive reads and aborts on detected movement of the working tree, index or context. This detects changes; it is not an atomic lock against a writer that changes and reverts a file between reads. Capture while the author is idle where possible. If consistency cannot be established, report that limitation.

Files are made read-only as an accident guard. The owner can still change permissions, so check integrity before using the report:

```sh
python3 <skill>/scripts/freeze_review.py --check <snapshot-dir>
```

Record the manifest's hash in the review packet as well. The integrity check detects source/patch/context drift relative to that manifest; it does not authenticate a manifest rewritten by an adversary.

## Boundaries

Submodules, conflicted index entries, multiple merge-bases and source symlinks escaping the snapshot fail explicitly. Working-copy capture also rejects sparse/skip-worktree entries, so missing sparse files cannot be misreported as deletions; branch and staged capture still use Git objects. Review each supported component at a pinned version, or obtain an equivalent safe export; do not silently omit it or report an empty diff. External **document** symlinks can be included through `--context`.

For probes that write bytecode, build outputs or local state, copy the candidate to a disposable workspace. Use isolated data and the pinned dependency versions. Record any difference between that environment and production. Keep the frozen input unchanged.

A non-Git project can use a supplied before/after export and content manifest. If only a patch is available, read it but disclose missing source/caller context. The helper is an implementation aid, not a prerequisite for useful limited review.
