#!/usr/bin/env python3
"""Check canonical numbered bibliography order against references.bib."""

from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXPECTED = [
    "sun2020survey", "murphy2022probabilistic", "mohsan2022uav", "poudel2023bioinspired",
    "hooshyar2023metaheuristic", "berahas2022quasi", "tordesillas2022faster", "zhou2021raptor",
    "zhou2021egoplanner", "romero2022mpcc", "aksungur2024bibliometric", "aydin2021hesapsal",
    "altun2025pso_gwo", "gezer2024hucresel", "cosar2023swarm", "acar2023tsp",
    "beskirli2021gradient", "sun2024bspline", "du2026fixedwing", "freitas2020pso",
    "wang2022gcopter", "blondel2024elements", "ye2021tgk", "zhou2021egoswarm",
    "dogan2024metasezgisel", "lv2025sdpgwo", "xu2026trajectory", "hohmann2022multiobjective",
    "zheng2025hsbgwo", "berahas2020robust", "galli2023monotone", "daspremont2021acceleration",
    "shami2022pso", "defossez2022simple", "katoch2021ga", "virtanen2020scipy",
    "phung2021spso", "jacewicz2022quadrotor",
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
