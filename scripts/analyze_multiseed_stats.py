#!/usr/bin/env python3
"""Reproducible paired analysis of the committed 30-seed simulation results."""

from __future__ import annotations

import argparse
import csv
import json
import math
import statistics
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "Kod/results/multi_seed_trials.csv"
OUTPUT = ROOT / "Kod/results/paired_stats_summary.json"
BOOTSTRAPS = 30_000
SEED = 20_261_217
T_CRITICAL_DF29 = 2.04523


def lcg_means(values: list[float]) -> list[float]:
    """Use a fixed LCG so the bootstrap summary is deterministic across platforms."""
    state = SEED
    n = len(values)
    means: list[float] = []
    for _ in range(BOOTSTRAPS):
        total = 0.0
        for _ in range(n):
            state = (1664525 * state + 1013904223) & 0xFFFFFFFF
            index = state / 4294967296.0
            total += values[int(index * n)]
        means.append(total / n)
    means.sort()
    return means


def percentile(sorted_values: list[float], q: float) -> float:
    return sorted_values[min(len(sorted_values) - 1, max(0, math.floor(q * len(sorted_values))))]


def summarize(values: list[float]) -> dict[str, object]:
    n = len(values)
    mean = statistics.mean(values)
    sd = statistics.stdev(values)
    margin = T_CRITICAL_DF29 * sd / math.sqrt(n)
    boot = lcg_means(values)
    return {
        "n_pairs": n,
        "mean_difference": round(mean, 4),
        "sample_sd": round(sd, 4),
        "paired_t_ci95": [round(mean - margin, 4), round(mean + margin, 4)],
        "paired_bootstrap_percentile_ci95": [
            round(percentile(boot, 0.025), 4),
            round(percentile(boot, 0.975), 4),
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--write", action="store_true")
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()

    with SOURCE.open(encoding="utf-8-sig", newline="") as stream:
        rows = list(csv.DictReader(stream))
    if len(rows) != 30:
        raise SystemExit(f"Expected 30 paired seeds; found {len(rows)}.")
    seeds = [int(row["seed"]) for row in rows]
    if sorted(seeds) != list(range(30)) or len(set(seeds)) != 30:
        raise SystemExit("Seed IDs must be unique and exactly 0..29.")

    def truth(value: str) -> bool:
        return value.strip().lower() in {"true", "1", "yes"}

    if not all(truth(r["pso_fb_passed"]) for r in rows):
        raise SystemExit("PSO + fallback does not pass safety for all 30 seeds.")
    if not all(truth(r["hybrid_passed"]) for r in rows):
        raise SystemExit("Hybrid does not pass safety for all 30 seeds.")

    length = [float(r["hybrid_length_m"]) - float(r["pso_fb_length_m"]) for r in rows]
    runtime = [
        float(r["hybrid_total_pipeline_time_s"]) - float(r["pso_fb_total_pipeline_time_s"])
        for r in rows
    ]
    clearance = [
        float(r["hybrid_min_clearance_m"]) - float(r["pso_fb_min_clearance_m"])
        for r in rows
    ]

    result = {
        "analysis": {
            "source": "Kod/results/multi_seed_trials.csv",
            "comparison": "hybrid_with_fallback minus pso_with_fallback",
            "seed_range": [0, 29],
            "n_pairs": 30,
            "bootstrap_resamples": BOOTSTRAPS,
            "bootstrap_seed": SEED,
            "paired_t_critical_df29_95": T_CRITICAL_DF29,
            "scope": "Exploratory paired simulation analysis; not real-flight validation.",
        },
        "safety_success": {
            "pso_with_fallback": {"passed": sum(truth(r["pso_fb_passed"]) for r in rows), "total": 30},
            "hybrid_with_fallback": {"passed": sum(truth(r["hybrid_passed"]) for r in rows), "total": 30},
            "pso_first_attempt": {"passed": sum(truth(r["pso_passed"]) for r in rows), "total": 30},
            "hybrid_lbfgs_converged": {
                "passed": sum(truth(r["hybrid_lbfgs_converged"]) for r in rows), "total": 30
            },
        },
        "mean_lengths_m": {
            "pso_with_fallback": round(statistics.mean(float(r["pso_fb_length_m"]) for r in rows), 4),
            "hybrid_with_fallback": round(statistics.mean(float(r["hybrid_length_m"]) for r in rows), 4),
        },
        "paired_differences": {
            "length_m": summarize(length),
            "total_pipeline_time_s": summarize(runtime),
            "minimum_clearance_m": summarize(clearance),
        },
    }
    encoded = json.dumps(result, ensure_ascii=False, indent=2) + "\n"

    if args.write:
        OUTPUT.write_text(encoded, encoding="utf-8")
        print(f"Wrote {OUTPUT.relative_to(ROOT)}")
        return 0
    if args.check:
        if not OUTPUT.exists():
            print("paired_stats_summary.json is missing; run with --write.")
            return 1
        try:
            stored = json.loads(OUTPUT.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            print(f"paired_stats_summary.json is unreadable: {exc}")
            return 1
        if stored != result:
            print("paired_stats_summary.json is stale; run with --write.")
            return 1
        print("OK: paired 30-seed statistics reproduce exactly.")
        return 0

    print(encoded, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
