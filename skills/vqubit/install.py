"""Install the V-Qubit skill into a Cline skills directory.

Run with ``python skills/vqubit/install.py``.  The default target is the
user's Cline skills directory (``~/.cline/skills``); pass a different path to
install somewhere else.  The install is additive: an existing installation is
replaced, but nothing else in the target directory is touched.
"""

from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SKILL_NAME = "vqubit"
FILES = ("SKILL.md", "skill.json")


def default_target() -> Path:
    """The user's Cline skills directory."""
    home = Path.home()
    candidate = home / ".cline" / "skills"
    if candidate.exists():
        return candidate
    return home / ".cline" / "skills"


def install(target: Path) -> Path:
    """Copy the skill into ``target`` and return the installed directory."""
    destination = Path(target) / SKILL_NAME
    destination.mkdir(parents=True, exist_ok=True)
    for name in FILES:
        source = HERE / name
        if source.exists():
            shutil.copy2(source, destination / name)
    manifest = json.loads((destination / "skill.json").read_text(encoding="utf-8"))
    print(f"installed the {manifest['name']} skill v{manifest['version']}")
    print(f"  into: {destination}")
    print(f"  files: {', '.join(sorted(p.name for p in destination.iterdir()))}")
    return destination


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--target",
        default=None,
        help="the skills directory to install into",
    )
    parser.add_argument(
        "--list",
        action="store_true",
        help="list the skill's contents without installing",
    )
    args = parser.parse_args(argv)
    if args.list:
        for name in FILES:
            path = HERE / name
            if path.exists():
                print(f"{name}: {path.stat().st_size} bytes")
        return 0
    target = Path(args.target) if args.target else default_target()
    install(target)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
