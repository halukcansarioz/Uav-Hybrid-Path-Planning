"""Eşleştirilmiş 30 tohumlu simülasyon sonuçları için parametrik olmayan analiz.

`Kod/results/multi_seed_trials.csv` (geniş format, her satır bir tohum) dosyasını
okuyarak her metrik için (`hybrid_* - pso_fb_*`):
- Ortalama ve örneklem standart sapması farkı
- Eşleştirilmiş Cohen's d etki büyüklüğü
- İki yönlü Wilcoxon işaretli sıra testi (istatistik ve p-değeri)
- Sabit tohumlu bootstrap %95 güven aralığı (varsayılan 30.000 tekrar)
hesaplar ve özet JSON çıktısı üretir.
"""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

import numpy as np
from scipy.stats import wilcoxon

DEFAULT_CSV = Path("Kod/results/multi_seed_trials.csv")
DEFAULT_OUT = Path("Kod/results/paired_nonparametric_summary.json")

# (özet_anahtarı, hibrit_sütun, referans_sütun)
METRIC_PAIRS = (
    ("length_m", "hybrid_length_m", "pso_fb_length_m"),
    ("total_pipeline_time_s", "hybrid_total_pipeline_time_s", "pso_fb_total_pipeline_time_s"),
    ("minimum_clearance_m", "hybrid_min_clearance_m", "pso_fb_min_clearance_m"),
)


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
    n_bootstrap: int = 30000,
    seed: int = 20261217,
) -> dict:
    with csv_path.open("r", encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))

    if not rows:
        raise ValueError(f"CSV dosyasında veri satırı bulunamadı: {csv_path}")

    results: dict[str, dict] = {}
    for metric_key, h_col, r_col in METRIC_PAIRS:
        valid = [r for r in rows if r.get(h_col, "") != "" and r.get(r_col, "") != ""]
        if not valid:
            raise ValueError(f"Gerekli sütunlar bulunamadı: {h_col}, {r_col}")
        h_vals = np.array([float(r[h_col]) for r in valid], dtype=float)
        r_vals = np.array([float(r[r_col]) for r in valid], dtype=float)
        results[metric_key] = _paired_summary(h_vals, r_vals, n_bootstrap=n_bootstrap, seed=seed)

    return {
        "source_csv": str(csv_path),
        "comparison": "hybrid_with_fallback minus pso_with_fallback",
        "n_pairs": len(rows),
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
