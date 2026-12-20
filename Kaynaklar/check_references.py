#!/usr/bin/env python3
"""Validate academic source years, types, count, and direct-document URL ratio."""

from __future__ import annotations

import csv
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BIB = ROOT / "Kaynaklar" / "references.bib"
MANIFEST = ROOT / "Kaynaklar" / "source_download_manifest.csv"
MINIMUM_REFERENCES = 20
MINIMUM_YEAR = 2021
MAX_DIRECT_DOCUMENT_SHARE = 0.20
ALLOWED_TYPES = {"book", "article", "inproceedings", "mastersthesis"}


def parse_entries(path: Path) -> list[dict]:
    source = path.read_text(encoding="utf-8")
    entries = []
    start_pattern = re.compile(r"@([A-Za-z]+)\s*\{")
    position = 0
    while match := start_pattern.search(source, position):
        entry_type = match.group(1).lower()
        opening = match.end() - 1
        depth = 0
        escaped = False
        closing = None
        for index in range(opening, len(source)):
            char = source[index]
            if char == "{" and not escaped:
                depth += 1
            elif char == "}" and not escaped:
                depth -= 1
                if depth == 0:
                    closing = index
                    break
            if char == "\\" and not escaped:
                escaped = True
            else:
                escaped = False
        if closing is None:
            raise ValueError(f"Unbalanced braces in entry at offset {match.start()}.")
        body = source[opening + 1:closing]
        key, comma, fields_text = body.partition(",")
        if not comma or not key.strip():
            raise ValueError(f"Missing citation key at offset {match.start()}.")
        fields = {
            name.lower()
            for name in re.findall(r"(?m)^\s*([A-Za-z][A-Za-z0-9_-]*)\s*=", fields_text)
        }
        year_match = re.search(r"(?m)^\s*year\s*=\s*\{?(\d{4})", fields_text)
        year = int(year_match.group(1)) if year_match else None
        entries.append({
            "type": entry_type,
            "key": key.strip(),
            "fields": fields,
            "year": year,
        })
        position = closing + 1
    return entries


def main() -> int:
    errors = []
    entries = parse_entries(BIB)
    keys = [entry["key"] for entry in entries]

    if len(entries) < MINIMUM_REFERENCES:
        errors.append(f"Found {len(entries)} references; at least {MINIMUM_REFERENCES} are required.")
    if len(keys) != len(set(keys)):
        errors.append("Duplicate BibTeX citation keys found.")

    for entry in entries:
        kind = entry["type"]
        fields = entry["fields"]
        key = entry["key"]
        year = entry["year"]

        if kind not in ALLOWED_TYPES:
            errors.append(f"{key}: unsupported/non-academic BibTeX type @{kind}.")
        if year is None or year < MINIMUM_YEAR:
            errors.append(f"{key}: publication year must be {MINIMUM_YEAR} or later.")
        if kind == "book" and not ({"author", "editor"} & fields):
            errors.append(f"{key}: book needs an author or editor.")
        if kind == "article" and not {"author", "title", "journal", "year"} <= fields:
            errors.append(f"{key}: journal article metadata is incomplete.")
        if kind == "inproceedings" and not {"author", "title", "booktitle", "year"} <= fields:
            errors.append(f"{key}: conference paper metadata is incomplete.")
        if kind == "mastersthesis" and not {"author", "title", "school", "year"} <= fields:
            errors.append(f"{key}: thesis metadata is incomplete.")

    if not MANIFEST.is_file():
        errors.append("source_download_manifest.csv is missing.")
        pdf_count = 0
    else:
        with MANIFEST.open(encoding="utf-8-sig", newline="") as handle:
            manifest = list(csv.DictReader(handle))
        pdf_count = len(manifest)
        if any(not row.get("pdf_url", "").strip() for row in manifest):
            errors.append("The download manifest has an empty PDF URL.")
        seen_numbers = [row.get("reference_no", "").strip() for row in manifest]
        if len(seen_numbers) != len(set(seen_numbers)):
            errors.append("The download manifest contains duplicate reference numbers.")

    share = pdf_count / max(len(entries), 1)
    if share >= MAX_DIRECT_DOCUMENT_SHARE:
        errors.append(
            f"Direct-document links are {pdf_count}/{len(entries)} ({share:.1%}); "
            "the share must be strictly below 20%."
        )

    counts = {}
    for entry in entries:
        counts[entry["type"]] = counts.get(entry["type"], 0) + 1

    expected_counts = {"book": 5, "article": 15, "inproceedings": 6, "mastersthesis": 6}
    if counts != expected_counts:
        errors.append(f"Unexpected source-type distribution: {counts}; expected {expected_counts}.")

    if errors:
        for error in errors:
            print(f"ERROR: {error}", file=sys.stderr)
        return 1

    print(
        f"OK: {len(entries)} academic sources, publication years {MINIMUM_YEAR}+; "
        f"types={counts}; direct PDF links={pdf_count}/{len(entries)} ({share:.1%})."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
