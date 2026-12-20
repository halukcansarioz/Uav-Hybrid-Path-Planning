#!/usr/bin/env python3
"""Check canonical bibliography order and uniqueness against references.bib."""

from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXPECTED = [
    "koubaa2021unmannedaerial",
    "koubaa2021deeplearning",
    "jazar2022appliedrobotics",
    "fahlstrom2022uavsystems",
    "martinezgarcia2022motionplanning",
    "zhou2021egoplanner",
    "phung2021spsouav",
    "xia2021multiuavgradient",
    "chu2022chaospso",
    "ma2022adaptiveuav",
    "yahia2023metaheuristicreview",
    "jones2023pathplanningsurvey",
    "husnain2023autonomousslr",
    "poudel2023bioinspiredsurvey",
    "aslan2023gdrrt",
    "tan2023multiuavpso",
    "sonny2023modifiedpsouav",
    "sun2024gradientbspline",
    "debnath2024geneticalgorithm",
    "fu2024gradientreplanning",
    "zhou2021egoswarm",
    "xu2022dpmpc",
    "zhang2022fixedwingvfh",
    "hohmann2022multiobjective",
    "xu2023visionbspline",
    "xu2023dynamicmapping",
    "chen2021fuzzyrrt",
    "say2021psothesis",
    "cortez2022dynamicresources",
    "liu2023visibilityuncertainty",
    "uzun2023pathplanning",
    "drago2023trajectoryml",
]


def main() -> int:
    source = (ROOT / "Kaynaklar" / "references.bib").read_text(encoding="utf-8")
    actual = re.findall(r"(?m)^@\w+\s*\{\s*([^,\s]+)\s*,", source)
    if actual != EXPECTED:
        print(f"Expected {len(EXPECTED)} records in canonical order; found {len(actual)}.")
        for number, (expected, found) in enumerate(zip(EXPECTED, actual), 1):
            if expected != found:
                print(f"First mismatch at [{number}]: expected {expected}, found {found}")
                break
        return 1
    if len(set(actual)) != len(EXPECTED):
        print("Duplicate BibTeX keys found.")
        return 1
    print(f"OK: {len(actual)} unique BibTeX entries match canonical references [1]-[{len(actual)}].")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
