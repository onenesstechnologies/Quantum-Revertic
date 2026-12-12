"""Install the Quantum Revertic skills into a Cline skills directory.

Run with ``python skills/vqubit/install.py``.  The default target is the
user's Cline skills directory (``~/.cline/skills``); pass a different path
to install somewhere else.  The install is additive: an existing
installation is replaced, but nothing else in the target directory is
touched.

Every skill directory under ``skills/`` is installed, so the campaign
skill and the V-Qubit skill are installed together.
"""

from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path
from typing import List

HERE = Path(__file__).resolve().parent
SKILLS_ROOT = HERE.parent

#: The files that make up a skill.
FILES = ("SKILL.md", "skill.json")


def default_target() -> Path:
    """The user's Cline skills directory."""
    home = Path.home()
    candidate = home / ".cline" / "skills"
    if candidate.exists():
        return candidate
    return home / ".cline" / "skills"


def skill_directories() -> List[Path]:
    """Every skill directory that can be installed."""
    out: List[Path] = []
    for entry in sorted(SKILLS_ROOT.iterdir()):
        if not entry.is_dir():
            continue
        if (entry / "SKILL.md").exists() and (entry / "skill.json").exists():
            out.append(entry)
    return out


def install_one(source: Path, target: Path) -> Path:
    """Copy one skill into ``target`` and return the installed directory."""
    destination = target / source.name
    destination.mkdir(parents=True, exist_ok=True)
    for name in FILES:
        origin = source / name
        if origin.exists():
            shutil.copy2(origin, destination / name)
    manifest = json.loads((destination / "skill.json").read_text(encoding="utf-8"))
    print(f"installed the {manifest['name']} skill v{manifest['version']}")
    print(f"  into: {destination}")
    print(f"  files: {', '.join(sorted(p.name for p in destination.iterdir()))}")
    return destination


def install(target: Path) -> List[Path]:
    """Install every skill and return the directories written."""
    target.mkdir(parents=True, exist_ok=True)
    return [install_one(source, target) for source in skill_directories()]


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
        for source in skill_directories():
            print(source.name)
            for name in FILES:
                origin = source / name
                if origin.exists():
                    print(f"  {name}: {origin.stat().st_size} bytes")
        return 0
    target = Path(args.target) if args.target else default_target()
    install(target)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
