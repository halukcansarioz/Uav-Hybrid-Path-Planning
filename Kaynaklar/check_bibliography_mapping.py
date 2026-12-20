#!/usr/bin/env python3
"""Check canonical numbered bibliography order against references.bib."""

from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXPECTED = [
    "bottou2018optimization", "boyd2004convex", "mohsan2022uav", "lavalle2006planning",
    "kochenderfer2019algorithms", "nocedal1980updating", "zucker2013chomp", "zhou2019fast",
    "zhou2021egoplanner", "ding2019bspline", "aksungur2024bibliometric",
    "aydin2021hesapsal", "cavus2017bee", "pakkan2010genetic", "ercan2013dynamic",
    "acar2023tsp", "beskirli2021gradient", "sun2024bspline", "du2026fixedwing", "freitas2020pso", "richter2016polynomial",
    "ratliff2009chomp", "oleynikova2016continuous", "zhou2021egoswarm",
    "koyuncu2006uav", "ucar2019routing", "xu2026trajectory",
    "hohmann2022multiobjective", "zhou_fastplanner", "byrd1995lbfgsb",
    "armijo1966", "nesterov1983", "shami2022pso", "kingma2015adam",
    "katoch2021ga", "virtanen2020scipy", "phung2021spso", "zeng2019energy",
]


def main() -> int:
    text = (ROOT / "Kaynaklar/references.bib").read_text(encoding="utf-8")
    actual = re.findall(r"^@\w+\s*\{\s*([^,\s]+)\s*,", text, flags=re.MULTILINE)
    if actual != EXPECTED:
        print(f"Expected {len(EXPECTED)} entries in canonical order; found {len(actual)}.")
        for number, (expected, found) in enumerate(zip(EXPECTED, actual), 1):
            if expected != found:
                print(f"First mismatch [{number}]: expected {expected}, found {found}")
                break
        return 1
    if len(set(actual)) != len(EXPECTED):
        print("BibTeX keys are not unique.")
        return 1
    print(f"OK: {len(actual)} unique BibTeX entries follow the canonical [1]-[{len(actual)}] order.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
