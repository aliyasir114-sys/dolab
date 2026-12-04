"""Check the restore generation register (ops/restore-generations.json; plan 4.10.1أ, design
docs/proposals/profile-deletion-ledger-v2.md section 5.3; notice #95).

The register only grows: one entry per database restore, appended at the end, each with a
generation above the one before it. Its highest generation is the minimum every deploy injects
as DOLAB_RESTORE_GENERATION (the deploy gate, step H). A change that removes, edits or reorders an
entry, or lowers a generation, could make a profile version handed out before a restore valid
again, so it is refused.

    python ops/check_restore_generations.py --base <file at the base> --head <file at the head>
    python ops/check_restore_generations.py --new --head <file>    (no register at the base yet)
    python ops/check_restore_generations.py --head <file>          (the file on its own)

A base that cannot be read as a register fails the check: append-only cannot be shown against it
(Copilot's review of #96). A new register must start empty.

Exit 0 if the head file is valid and only appends to the base file; 1 otherwise, with the reasons.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import date
from pathlib import Path

FIELDS = ("date", "backup_id", "generation")
BACKUP_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9._:/-]{0,199}")


def load(text: str, label: str) -> tuple[list[dict], list[str]]:
    try:
        data = json.loads(text)
    except json.JSONDecodeError as error:
        return [], [f"{label}: not JSON ({error.msg} at line {error.lineno})"]
    if not isinstance(data, list):
        return [], [f"{label}: must be a JSON list"]
    return data, []


def validate(entries: list, label: str) -> list[str]:
    problems: list[str] = []
    previous = 0
    for n, entry in enumerate(entries, 1):
        where = f"{label}: entry {n}"
        if not isinstance(entry, dict) or tuple(sorted(entry)) != tuple(sorted(FIELDS)):
            problems.append(f"{where}: must have exactly the fields {', '.join(FIELDS)}")
            continue
        day, backup, generation = entry["date"], entry["backup_id"], entry["generation"]
        try:
            if not isinstance(day, str) or date.fromisoformat(day).isoformat() != day:
                raise ValueError
        except ValueError:
            problems.append(f"{where}: date must be YYYY-MM-DD")
        if not isinstance(backup, str) or not BACKUP_ID.fullmatch(backup):
            problems.append(f"{where}: backup_id must be a non-empty identifier")
        if type(generation) is not int or generation <= previous:
            problems.append(f"{where}: generation must be an integer above {previous}")
        else:
            previous = generation
    return problems


def check(base_text: str | None, head_text: str) -> list[str]:
    head, problems = load(head_text, "head")
    if problems:
        return problems
    problems = validate(head, "head")
    if base_text is None:
        return problems
    base, base_problems = load(base_text, "base")
    base_problems = base_problems or validate(base, "base")
    if base_problems:
        return problems + base_problems + ["the base register is not valid, so append-only cannot be checked; "
                                           "repair the base first"]
    if len(head) < len(base) or head[: len(base)] != base:
        problems.append("only appending is allowed: an existing entry was removed, changed or moved")
    return problems


def check_new(head_text: str) -> list[str]:
    """No register at the base: the one introduced must be valid and empty (generation 0)."""
    head, problems = load(head_text, "head")
    if problems:
        return problems
    problems = validate(head, "head")
    if head:
        problems.append("a new register must start empty ([]); generations are appended afterwards")
    return problems


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--base", type=Path, help="the register at the base (absent: the file is new)")
    parser.add_argument("--new", action="store_true", help="there is no register at the base yet")
    parser.add_argument("--head", type=Path, required=True, help="the register as changed")
    args = parser.parse_args(argv)
    if args.new and args.base:
        parser.error("--new and --base exclude each other")
    head = args.head.read_text(encoding="utf-8")
    if args.new:
        problems = check_new(head)
    elif args.base:
        problems = check(args.base.read_text(encoding="utf-8"), head)  # a missing base file fails
    else:
        problems = check(None, head)
    for problem in problems:
        print(f"restore-generations: {problem}", file=sys.stderr)
    if not problems:
        print("restore-generations: valid, append-only")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
