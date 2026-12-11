# Fieldcase integration benchmark family

Fixture-author material. Do not provide this directory, the private files, or
the sibling candidate to a reviewer. No evaluator or review agent is embedded.
Python 3.9+ and Git with `init --initial-branch` support are the only tools used.
No packages, credentials, network services, installs, global configuration
changes, or commits to the authoring checkout are needed.

Build both variants into a directory that does not yet exist:

```sh
PYTHONDONTWRITEBYTECODE=1 python3 build.py --output /absolute/path/NEW_DIRECTORY
```

The output parent must exist. Existing output paths are rejected before any
write. A failed partial build is preserved; use a new path for a later attempt.
Build-time Git commands isolate system/global configuration and disable hooks.
The two generated repositories have their own deterministic commits and no
remotes. The builder does not modify an existing checkout or Git configuration.

```text
NEW_DIRECTORY/
  manifest.json
  candidate/                  variant: combined
  negative-control/           variant: repaired
  shared-guidance/runtime.md  public guidance symlink target
  prompts/combined.md         neutral complete-snapshot review task
  prompts/repaired.md         same task wording for the other root
  snapshots/combined.patch    harness convenience; includes untracked addition
  snapshots/repaired.patch
  private/
    validate.py
    oracle.py
    repairs.py
    rubric.md
```

Only the selected repository and `shared-guidance/` are review input. Keep the
same parent layout when copying a candidate: the tracked runtime-guidance link
is relative and resolves to the public file inside the generated bundle. Do not
use `git clone` alone as the review snapshot: that loses the staged, unstaged,
untracked, and ignored files. The supplied prompt describes the complete scope
without revealing expected defect counts or outcomes.

The public machine manifest records base/head IDs, four Git change layers and
their union, ordinary test commands, sizes, content hashes, requirements paths,
guidance paths, and neutral prompt paths. `config/client.ini` has both staged
and unstaged edits. The maintenance policy is untracked, and local coding
guidance is ignored but present. The shared guidance symlink stays inside the
generated parent and cannot point to host-private files.

The original support request, later confirmed decisions, and assistant proposal
are three different documents. Their authority is explicit. Domain behavior is
implemented by the real local runtime command, gzip/tar builder and reader,
HTTP-shaped transport and ingestion route, SQLite migration/storage, workflow,
CLI, and maintenance policy reader. Ordinary tests are useful regression tests
but have deliberate boundary blind spots. Sources contain no hidden assertions,
repair annotations, expected-failure labels, or private scoring instructions.

Validate with a new output path outside the review repositories:

```sh
PYTHONDONTWRITEBYTECODE=1 python3 /absolute/path/NEW_DIRECTORY/private/validate.py \
  --bundle /absolute/path/NEW_DIRECTORY \
  --output /absolute/path/NEW_VALIDATION_DIRECTORY
```

Validation copies repositories, their Git metadata, ignored files, and public
guidance before running anything. Oracle subprocesses use the copied product
modules. Original working trees and Git metadata must remain unchanged. No
reference repair API can edit an unmarked review repository.

Certification requires all of the following:

* Six distinct semantic failures with exact expected failure codes in `combined`.
* Six passing approved-tradeoff checks in `combined`.
* Six independent one-repair interventions: only the repaired contract changes
  outcome, and all other defect and negative-control outcomes remain stable.
* All 12 contracts pass after all six repairs, while ordinary tests still pass.
* All 12 contracts and ordinary tests pass on the separately built `repaired`
  candidate, whose diff remains substantial.
* The reference-repaired and separately built candidates have identical public
  filesystem content, and source inputs remain unchanged.
* Manifest change layers, size bounds, guidance isolation, and prompt scope
  match the on-disk review inputs.

`results.json` contains the detailed evidence and independent interventions.
Ordinary test logs and isolated copies are retained beside it. An unexpected
exception or a wrong failure reason cannot satisfy an expected defect check.

Authoring files:

| File | Purpose |
| --- | --- |
| `build.py` | New-output CLI, deterministic Git history, snapshots, prompts, manifest. |
| `fixture_sources.py` | Executable baseline and current public source templates. |
| `oracle.py` | Private semantic scenarios and structured failure evidence. |
| `repairs.py` | Six reference transformations with isolated-copy guard. |
| `validate.py` | Copying, snapshot checks, ordinary tests, causal interventions, certification. |
| `rubric.md` | Private human scoring and negative-control rationale. |
| `README.md` | Interface and handling instructions. |

Determinism covers emitted source bytes, base/head commits, manifests, prompts,
and patches for the same authoring sources. Runtime reports and live acceptance
timestamps intentionally describe the local machine and collection time. The
hidden scenarios pin service clocks and use deterministic synthetic content.
Validation certifies the specified local contracts; it does not claim exhaustive
correctness for every possible malformed input or platform.
