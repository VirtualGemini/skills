# Review snapshots

Use the user's requested scope. Do not add, stash, commit, switch branches, or change the source index merely to review.

## Git capture

Keep the earliest available inventory of input hashes, modes, links and Git metadata. Capture before any exploratory `git status`, `git diff` or test. Some worktree commands refresh the source index even with `GIT_OPTIONAL_LOCKS=0`. If earlier commands already ran, report the unobserved interval. Never reset the baseline to erase a difference.

Make the helper the first Git operation when possible. It locates the checkout and active index and records Git metadata before reading candidate content. Use an absolute, new output directory in permitted scratch space outside the repository.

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

`--base` is required for branch/worktree. Staged/unstaged use their fixed baselines and reject `--base`. Add `--context /absolute/spec.md` for each relevant document outside the selected source snapshot, including readable ignored or symlinked standards. The helper copies the resolved document content and records its source and hash. This copies context only; it does not exempt a source symlink from the boundaries below.

The output contains:

- `base/` and `candidate/`: full source for those versions, without `.git`, ignored build outputs or installed dependencies.
- `review.patch`: a binary-capable diff between those frozen trees. Paths include `base/` and `candidate/`.
- `manifest.json`: changed paths, before/after hashes, commit IDs, context copies and capture limitations.
- `context/`: supplied standards and specification documents.

Use the manifest and frozen patch for discovery. They compare content and executable bits. An index refresh setting alone can leave timestamp-only paths in a live name listing. Include non-ignored new files for `worktree` even though ordinary `git diff` omits them.

### Optional worktree diagnostic

Only if a tracked, unstaged Git comparison is necessary in an ordinary checkout with a regular, full index, copy the active index from the manifest to a fresh private directory outside the source. Verify the active path and raw hash still match. Set `repo` to the checkout root, `index` to the recorded absolute path and `scratch` to an authorized absolute directory. Use a separate file for each command.

```sh
(
  set -eu
  copy=$(mktemp -d "$scratch/index.XXXXXXXX")
  trap 'rm -f "$copy/index" "$copy/index.lock" && rmdir "$copy"' EXIT
  cp "$index" "$copy/index"
  GIT_INDEX_FILE="$copy/index" GIT_OPTIONAL_LOCKS=0 \
    git -C "$repo" -c core.fsmonitor=false -c diff.autoRefreshIndex=true \
    diff --no-ext-diff --no-textconv --name-status -z --
)
```

The command enables refresh only on the copy, including when local configuration disables it. Never copy the refreshed index back. Reconcile the selected scope against frozen content. For a missing, split or sparse index, linked checkout, filters or uncertain conditions, skip this diagnostic. Use the frozen comparison or disclose the limitation.

### Reviewer inputs and checks

Send the Design reviewer only its separate problem packet and selected base files for stage A. Withhold the snapshot root, manifest, patch and solution-bearing documents until the primary reads the assessment. Other reviewers get the frozen paths relevant to their brief.

The helper compares consecutive reads and aborts on detected movement of the working tree, index or context. This detects changes; it is not an atomic lock against a writer that changes and reverts a file between reads. Capture while the author is idle where possible. If consistency cannot be established, report that limitation.

The exported files are read-only as an accident guard. Save the manifest hash separately and compare it again before reporting. To verify both the packet and the recorded source Git metadata, run once after primary verification.

```sh
python3 <skill>/scripts/freeze_review.py --check-source <snapshot-dir>
```

This checks the packet first. `--check <snapshot-dir>` checks the packet alone, useful if source access is unavailable or to isolate a failure. A passing packet can coexist with changed source metadata.

Report each comparison separately.

- Git receipts cover the immediate symbolic `HEAD` target, its raw object and commit, refs including symbolic targets, and the active and pinned index paths and raw SHA-256. Schema 4 also records index permissions, or absence when there was no index. Earlier receipts cannot establish mode preservation. `index_mode_verified` requires a recorded, present index and a successful source check.
- Compare parsed staged entries separately when available. A clean status or unchanged entries cannot establish raw index preservation. A byte change alone does not identify the writer or demonstrate a staged content change.
- Compare before/after inventories for working files, ignored documents, links, permissions and external context. The Git check alone does not verify these. Name exactly what changed and what was unobserved, including any missing preflight evidence.

## Boundaries

Submodules, conflicted index entries, multiple merge-bases and source symlinks escaping the snapshot fail explicitly. Working-copy capture also rejects sparse/skip-worktree entries, so missing sparse files cannot be misreported as deletions; branch and staged capture still use Git objects. Review each supported component at a pinned version, or obtain an equivalent safe export; do not silently omit it or report an empty diff.

An external **document** symlink can be supplied through `--context` when the link itself is absent from both selected source trees, for example an ignored standards link. If either tree contains the external link, capture fails without publishing a snapshot, even when that exact link is also supplied through `--context`. This includes tracked document links and non-ignored new links included by `worktree`. The context copy cannot replace, redirect or omit a source entry: that would change its mode or target and the resulting diff.

For that case, use a limited review packet containing the pinned Git diff, each original link target and mode, and a frozen regular-file copy of the document. Disclose that a full source snapshot is unavailable. Alternatively, obtain before/after safe exports with every link's original target and mode recorded as inert metadata alongside the original diff. Keep source links unchanged and never retain live external links in an export.

For probes, create a separate writable copy under permitted scratch space. Preserve links as links. Set temporary and cache paths there and use isolated data and pinned dependencies. Keep the packet and original inputs read-only. Record differences from production.

A non-Git project can use a supplied before/after export and content manifest. If only a patch is available, read it but disclose missing source/caller context. The helper is an implementation aid, not a prerequisite for useful limited review.
