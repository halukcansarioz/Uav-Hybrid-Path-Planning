#!/usr/bin/env python3
"""Validate BibTeX entry structure and essential metadata without third-party packages."""

from __future__ import annotations

import re
import sys
from pathlib import Path

ENTRY_START = re.compile(r"@([A-Za-z]+)\s*\{")
FIELD_NAME = re.compile(r"^\s*([A-Za-z][A-Za-z0-9_-]*)\s*=", re.MULTILINE)
REQUIRED_FIELDS = {
    "article": {"author", "title", "journal", "year"},
    "book": {"author", "title", "year", "publisher"},
    "inproceedings": {"author", "title", "booktitle", "year"},
    "mastersthesis": {"author", "title", "school", "year"},
    "misc": {"title", "url"},
}


def matching_brace(text: str, opening: int) -> int:
    """Return the matching closing brace, respecting escaped braces."""
    depth = 0
    backslashes = 0
    for index in range(opening, len(text)):
        char = text[index]
        escaped = backslashes % 2 == 1
        if char == "{" and not escaped:
            depth += 1
        elif char == "}" and not escaped:
            depth -= 1
            if depth == 0:
                return index
        backslashes = backslashes + 1 if char == "\\" else 0
    return -1


def validate(path: Path) -> list[str]:
    text = path.read_text(encoding="utf-8")
    errors: list[str] = []
    seen: set[str] = set()
    entries = 0
    position = 0

    while match := ENTRY_START.search(text, position):
        entries += 1
        entry_type = match.group(1).lower()
        opening = match.end() - 1
        closing = matching_brace(text, opening)
        if closing < 0:
            errors.append(f"Entry starting at line {text.count(chr(10), 0, match.start()) + 1} has unbalanced braces.")
            break

        body = text[opening + 1 : closing]
        key_part, separator, field_text = body.partition(",")
        key = key_part.strip()
        line = text.count("\n", 0, match.start()) + 1

        if not separator or not key:
            errors.append(f"Entry at line {line} is missing its citation key or field separator.")
        else:
            if key in seen:
                errors.append(f"Duplicate BibTeX key: {key}")
            seen.add(key)

            if entry_type not in REQUIRED_FIELDS:
                errors.append(f"{key}: unsupported entry type @{entry_type}.")
            else:
                fields = {name.lower() for name in FIELD_NAME.findall(field_text)}
                missing = sorted(REQUIRED_FIELDS[entry_type] - fields)
                if missing:
                    errors.append(f"{key}: missing required field(s): {', '.join(missing)}.")

        position = closing + 1

    if entries == 0:
        errors.append("No BibTeX entries were found.")
    return errors


def main() -> int:
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).with_name("references.bib")
    if not path.is_file():
        print(f"ERROR: BibTeX file not found: {path}", file=sys.stderr)
        return 2

    errors = validate(path)
    if errors:
        for error in errors:
            print(f"ERROR: {error}", file=sys.stderr)
        return 1

    entry_count = len(ENTRY_START.findall(path.read_text(encoding="utf-8")))
    print(f"OK: BibTeX structure valid ({path}; {entry_count} entries).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
