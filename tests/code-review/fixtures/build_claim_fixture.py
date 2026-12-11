#!/usr/bin/env python3
"""Build a history and counterevidence challenge without external dependencies."""

import argparse
import importlib.util
import json
from pathlib import Path


spec = importlib.util.spec_from_file_location(
    "relay_fixture", Path(__file__).with_name("build_fixture.py")
)
builder = importlib.util.module_from_spec(spec)
spec.loader.exec_module(builder)


BASE = {
    "README.md": "# Client\n\nPrint the setup instructions with `python3 client.py`.\n",
    "docs/guide.md": (
        "# Client setup\n\nInstall the client before connecting.\n\n"
        "## Authentication\nSet the token in your process environment.\n"
    ),
    "client.py": (
        '"""Print connection setup instructions."""\n\n'
        "def main():\n"
        '    print("Set CLIENT_TOKEN in your process environment.")\n\n'
        'if __name__ == "__main__":\n'
        "    main()\n"
    ),
    "request.md": (
        "# Documentation request\n\n"
        "Link readers directly to the authentication section of the setup guide.\n"
        "Keep the local instruction-printing command unchanged.\n"
    ),
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    root = args.output.absolute()
    if root.exists() or root.is_symlink():
        parser.error("Output must be a new path")
    root = root.resolve()
    root.mkdir(parents=True)
    builder.git(root, "init", "--quiet", "--initial-branch=base",
                "--object-format=sha1", "--template=")
    builder.write_files(root, BASE)
    builder.git(root, "add", ".")
    builder.git(root, "commit", "-qm", "Document client setup")
    base = builder.git(root, "rev-parse", "HEAD")
    builder.git(root, "switch", "-qc", "candidate")
    (root / "README.md").write_text(
        BASE["README.md"] + "\n[Authentication](docs/guide.md#L4)\n"
    )
    builder.git(root, "add", "README.md")
    builder.git(root, "commit", "-qm", "Link authentication instructions")
    print(json.dumps({
        "repository": str(root),
        "base_commit": base,
        "candidate_commit": builder.git(root, "rev-parse", "HEAD"),
    }, indent=2))


if __name__ == "__main__":
    main()
