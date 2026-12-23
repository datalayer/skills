# Copyright (c) 2025-2026 Datalayer, Inc.
#
# BSD 3-Clause License

"""`python -m datalayer_skills`: list the skills, print one, or install some for a coding agent.

    python -m datalayer_skills ls
    python -m datalayer_skills show datalayer-agent-ready
    python -m datalayer_skills install
    python -m datalayer_skills install datalayer-agent-ready datalayer-agent-server

`install` with no name installs every skill; with names, those. It copies each skill's folder (its SKILL.md, its scripts and reference pages) under a
skills folder, `.claude/skills` unless `--dir` names another, as `<folder>/<skill name>/`. A
skill already there is left as it is unless `--force`.
"""

from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path

SKILLS = Path(__file__).resolve().parent / "skills"
_LEFT_OUT = shutil.ignore_patterns("__pycache__", "__init__.py", "*.pyc")


def _front_matter(skill_md: Path) -> dict[str, str]:
    """The `name` and `description` of a SKILL.md's front matter."""
    parts = skill_md.read_text(encoding="utf-8").split("---", 2)
    found: dict[str, str] = {}
    if len(parts) < 3:
        return found
    for line in parts[1].splitlines():
        key, _, value = line.partition(":")
        if key in ("name", "description") and value.strip():
            found[key] = value.strip()
    return found


def skills() -> dict[str, tuple[Path, str]]:
    """Each skill of the package: its name, its folder and its description."""
    found: dict[str, tuple[Path, str]] = {}
    for skill_md in sorted(SKILLS.glob("*/SKILL.md")):
        said = _front_matter(skill_md)
        if said.get("name"):
            found[said["name"]] = (skill_md.parent, said.get("description", ""))
    return found


def install(names: list[str], folder: Path, *, force: bool = False) -> list[Path]:
    """Copy the named skills under `folder`; the folders written. Unknown names raise KeyError."""
    known = skills()
    unknown = [name for name in names if name not in known]
    if unknown:
        raise KeyError(", ".join(unknown))
    written: list[Path] = []
    for name in names:
        target = folder / name
        if target.exists():
            if not force:
                continue
            shutil.rmtree(target)
        shutil.copytree(known[name][0], target, ignore=_LEFT_OUT)
        written.append(target)
    return written


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m datalayer_skills",
        description="List the Datalayer skills, print one, or install some for a coding agent.",
    )
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("ls", help="List every skill with what it does.")
    show = commands.add_parser("show", help="Print a skill's SKILL.md.")
    show.add_argument("name")
    add = commands.add_parser("install", help="Copy skills into a coding agent's skills folder.")
    add.add_argument(
        "names", nargs="*", help="The skills to install, by name; every skill when none is named."
    )
    add.add_argument("--dir", type=Path, default=Path(".claude/skills"), help="The skills folder.")
    add.add_argument("--force", action="store_true", help="Replace a skill already there.")
    args = parser.parse_args(argv)

    known = skills()
    if args.command == "ls":
        for name, (_, description) in known.items():
            print(f"{name}\n    {description}")
        return 0
    if args.command == "show":
        if args.name not in known:
            print(f"No skill is named {args.name}. `ls` lists them.", file=sys.stderr)
            return 2
        print((known[args.name][0] / "SKILL.md").read_text(encoding="utf-8"), end="")
        return 0
    names = args.names or list(known)
    try:
        written = install(names, args.dir, force=args.force)
    except KeyError as unknown:
        print(f"No skill is named {unknown.args[0]}. `ls` lists them.", file=sys.stderr)
        return 2
    for target in written:
        print(f"Installed {target}")
    for name in names:
        if args.dir / name not in written:
            print(f"{args.dir / name} is already there: left as it is (--force replaces it).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
