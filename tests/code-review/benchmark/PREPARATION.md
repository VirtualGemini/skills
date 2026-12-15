# Preparing isolated evaluations

`prepare_evaluations.py` is a standard-library helper for Python 3.9+. It only
prepares files. It does not build fixtures, run models, grade reports, invoke
Git, install anything or change global configuration. Supply public inputs
that have already been generated and separately validated.

Write an explicit JSON list of cases, for example:

```json
[
  {
    "id": "public-example",
    "round": 1,
    "base": "caller-recorded-base",
    "head": "caller-recorded-head",
    "repository": "repository",
    "copies": [
      ["public/repository", "repository"],
      ["public/docs/request.md", "docs/request.md"]
    ],
    "prompt": "Review {REPOSITORY} against {INPUT}/docs/request.md."
  }
]
```

`id`, `prompt` and `copies` are required. `repository` defaults to `repository`
and must name a copied directory. Optional `round`, `base`, `head` and
`candidate` metadata are recorded as supplied, without interpreting or
independently verifying them. Only `{INPUT}` and `{REPOSITORY}` are substituted
in the task prompt. No prompt is loaded from an oracle or discovered fixture.

Each copy is `[source, relative_destination]`. Relative sources are resolved
against the cases JSON directory. Each selected directory explicitly
allowlists its entire subtree, including dotfiles and Git metadata. List
individual files when a directory contains material that reviewers must not
receive. The helper does not infer which files are public. It never searches
outside selected trees, copies sibling directories automatically or follows
directory symlinks while enumerating inputs.

Relative symlink text is preserved. A link's resolved target must also be
present in the explicitly selected copy layout and map to the same source.
For example, `repository/request.md -> ../docs/request.md` works with the
allowlist above. The helper rejects absent targets, escaping links, absolute
links, cycles and overlapping copy destinations. Assigned skill directories
are copied in full, including their resources, with the same symlink checks.
Each must contain `SKILL.md`; external skill links must first be exported into
the assigned directory by the caller.

Prepare a matrix with explicit skill directories, model names and output:

```sh
python3 -B tests/code-review/benchmark/prepare_evaluations.py \
  --cases /tmp/public-cases.json \
  --arm upstream=/tmp/frozen-upstream \
  --arm enhanced=/tmp/frozen-enhanced \
  --model model-a --model model-b \
  --repetitions 1 \
  --output /tmp/fresh-prepared
```

Arm directories and output paths are resolved against the invoking directory.
The output must not exist, and its parent must already exist. Output cannot
overlap the cases file, selected input paths or skill directories, including
through symlinked parents. The complete batch is validated before copying.
Copies are staged beside the output and cleaned up on failure. Existing
outputs are refused, including empty directories and dangling symlinks.
After staging, the helper reserves the destination with an exclusive directory
creation before moving the prepared entries. Publication is not an atomic
directory snapshot; consume `tasks.json` only after preparation exits zero.

Runs use opaque names such as `eval-001`, ordered by repetition, case id,
model and arm name. Names do not encode the case, model or arm. Each run has
independent `input/` and `skill/` copies, `prompt.md` and `prepared.json`.
The output also contains `tasks.json`, a JSON list accepted directly by
`run_evaluations.py --tasks`. The runner creates each run's `artifacts/` when
execution begins. Preparation never launches evaluations.

Each task records the model argument exactly, the runner's `ultra` reasoning
setting, case/arm/repetition identity, original cases JSON SHA-256, exact
UTF-8 prompt SHA-256, and complete input and skill inventories. Inventories
record every file's SHA-256 and permission mode, directory presence and
symlink text. Aggregate tree SHA-256 values hash the corresponding inventory
serialized as sorted, two-space-indented JSON with a final newline. A
symlink's target file contents appear under its separately copied target.
These records freeze what was prepared rather than attesting a backend model
identity. The runner checks these file, link and prompt records before starting
a model, rejects a different child-agent limit, and records its own source
hash. It compares source inventories again after the run. These checks detect
drift at the recorded boundaries; they do not lock a concurrently edited input.

Every prompt applies the same execution conditions: fresh reviewer contexts,
at most two open children by default, no nested leaves, no network, unchanged
inputs/index/refs/skill, writes only under artifacts, local probes in disposable
copies, and checkpoint/resume across compaction without adding review rounds.
`--max-agents 1` can reduce the prompt's child cap. Use the same cap in the
runner and retain its default one coordinator, two reserved slots and total
five slots. The prompt's conditions supplement the runner sandbox; preparation
does not enforce runtime filesystem isolation.

Optionally pass `--python /absolute/path/to/python3` to name an existing
executable interpreter in every prompt. This avoids relying on a login shell's
PATH for probes. No interpreter argument is required for normal preparation.
When executing, pass the same path to the runner's `--python` option if its
child PATH also needs it. Keep source trees stable during preparation; this
helper does not lock or snapshot concurrently changing sources. Prepared
metadata is for the harness and contains arm/model identity even though root
names and review prompts omit that identity.

Run the offline preparation tests without fixtures or model calls:

```sh
python3 -B -m unittest discover -s tests/code-review \
  -p 'test_benchmark_preparation.py' -v
```
