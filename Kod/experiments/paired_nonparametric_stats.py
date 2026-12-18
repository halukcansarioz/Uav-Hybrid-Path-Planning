"""Eşleştirilmiş 30 tohumlu simülasyon sonuçları için parametrik olmayan analiz.

`Kod/results/multi_seed_trials.csv` dosyasını okuyarak her metrik için:
- Ortalama ve örneklem standart sapması farkı (hibrit - PSO+kurtarma)
- Eşleştirilmiş Cohen's d etki büyüklüğü
- İki yönlü Wilcoxon işaretli sıra testi (istatistik ve p-değeri)
- Sabit tohumlu bootstrap %95 güven aralığı (varsayılan 30.000 tekrar)
hesaplar ve özet JSON çıktısı üretir.
"""
from __future__ import annotations

import argparse
import csv
import json
from collections import defaultdict
from pathlib import Path

import numpy as np
from scipy.stats import wilcoxon

DEFAULT_CSV = Path("Kod/results/multi_seed_trials.csv")
DEFAULT_OUT = Path("Kod/results/paired_nonparametric_summary.json")
METRICS = ("length_m", "total_pipeline_time_s", "minimum_clearance_m")


def _paired_summary(
    hybrid: np.ndarray,
    reference: np.ndarray,
    n_bootstrap: int = 30000,
    seed: int = 20261217,
) -> dict:
    diff = np.asarray(hybrid, dtype=float) - np.asarray(reference, dtype=float)
    n = len(diff)
    mean_diff = float(np.mean(diff))
    std_diff = float(np.std(diff, ddof=1)) if n > 1 else 0.0
    cohens_d = mean_diff / std_diff if std_diff > 1e-12 else 0.0

    if n == 0 or np.allclose(diff, 0.0):
        w_stat, w_p = 0.0, 1.0
    else:
        w = wilcoxon(diff, zero_method="wilcox", alternative="two-sided")
        w_stat, w_p = float(w.statistic), float(w.pvalue)

    rng = np.random.default_rng(seed)
    idx = rng.integers(0, n, size=(n_bootstrap, n))
    boot_means = np.mean(diff[idx], axis=1)
    ci_low, ci_high = np.percentile(boot_means, [2.5, 97.5])

    return {
        "n_pairs": int(n),
        "mean_diff": round(mean_diff, 4),
        "std_diff": round(std_diff, 4),
        "cohens_d_paired": round(cohens_d, 4),
        "wilcoxon_statistic": round(w_stat, 4),
        "wilcoxon_p_value": float(w_p),
        "bootstrap_ci_95": [round(float(ci_low), 4), round(float(ci_high), 4)],
    }


def analyze_csv(
    csv_path: Path,
    hybrid_name: str = "hybrid_with_fallback",
    reference_name: str = "pso_with_fallback",
    n_bootstrap: int = 30000,
    seed: int = 20261217,
) -> dict:
    by_seed: dict[str, dict[str, dict[str, float]]] = defaultdict(dict)
    with csv_path.open("r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            method = row.get("method") or row.get("yontem") or ""
            seed_id = row.get("seed") or row.get("seed_id") or ""
            if method in (hybrid_name, reference_name):
                by_seed[seed_id][method] = {
                    m: float(row[m]) for m in METRICS if m in row and row[m] != ""
                }

    paired_seeds = sorted(
        s for s, entries in by_seed.items() if hybrid_name in entries and reference_name in entries
    )
    if not paired_seeds:
        raise ValueError(f"Eşleşen tohum bulunamadı: {hybrid_name} vs {reference_name}")

    results: dict[str, dict] = {}
    for metric in METRICS:
        valid = [s for s in paired_seeds if metric in by_seed[s][hybrid_name] and metric in by_seed[s][reference_name]]
        if not valid:
            continue
        h_vals = np.array([by_seed[s][hybrid_name][metric] for s in valid], dtype=float)
        r_vals = np.array([by_seed[s][reference_name][metric] for s in valid], dtype=float)
        results[metric] = _paired_summary(h_vals, r_vals, n_bootstrap=n_bootstrap, seed=seed)

    return {
        "source_csv": str(csv_path),
        "comparison": f"{hybrid_name} minus {reference_name}",
        "n_pairs": len(paired_seeds),
        "bootstrap_resamples": int(n_bootstrap),
        "bootstrap_seed": int(seed),
        "metrics": results,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Eşleştirilmiş Wilcoxon ve Cohen's d analizi")
    parser.add_argument("--csv", type=Path, default=DEFAULT_CSV)
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    parser.add_argument("--bootstrap", type=int, default=30000)
    parser.add_argument("--seed", type=int, default=20261217)
    args = parser.parse_args()

    summary = analyze_csv(args.csv, n_bootstrap=args.bootstrap, seed=args.seed)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"OK: {summary['n_pairs']} eşleştirilmiş tohum analiz edildi -> {args.out}")


if __name__ == "__main__":
    main()
