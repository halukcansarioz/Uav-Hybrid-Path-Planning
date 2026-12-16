"""30 farklı rastgelelik tohumu (seed = 0..29) ile çoklu-seed istatistiksel doğrulama betiği.

Hem tek-deneme (n_parcacik=60) hem de aynı yeniden deneme ve parçacık ayarıyla
(max_deneme=4, parçacık=60..120) Sadece PSO + Kurtarma vs Hibrit + Kurtarma
sonuçlarını ayrı ayrı raporlar.
"""

import csv
import json
import os
import sys
import time
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import iha_hibrit_rota_planlama as sim


def _pso_guvenli_rota_uret(tohum: int, baslangic_parcacik: int = 60, n_iter_pso: int = 120, max_deneme: int = 4, optimizasyon_payi: float = sim.GUVENLIK_PAYI):
    """Sadece PSO için aynı yeniden deneme ve parçacık ayarı (60, 80, 100, 120; L-BFGS-B adımı olmadan)."""
    en_iyi = None
    toplam_opt_sure = 0.0
    toplam_guv_sure = 0.0
    for deneme in range(max_deneme):
        aktif_tohum = int(tohum) + deneme * 17
        aktif_parcacik = int(baslangic_parcacik) + deneme * 20
        np.random.seed(aktif_tohum)
        wps_pso, _, t_pso = sim.pso_calistir(n_wp=6, n_parcacik=aktif_parcacik, n_iter=n_iter_pso, guvenlik_payi=optimizasyon_payi)
        P_pso = sim.cokgen_ornekle(wps_pso, n_ornek=150)
        t_g0 = time.perf_counter()
        kabul_pso = sim.guvenlik_kabul_kontrolu(wps_pso, bspline=False)
        t_guv = time.perf_counter() - t_g0
        toplam_opt_sure += t_pso
        toplam_guv_sure += t_guv
        m_pso = sim.metrik_hesapla(P_pso, ham_waypointler=wps_pso)
        aday = {
            "m": m_pso,
            "kabul": kabul_pso,
            "attempts": deneme + 1,
            "opt_time_s": toplam_opt_sure,
            "safety_time_s": toplam_guv_sure,
            "total_time_s": toplam_opt_sure + toplam_guv_sure,
        }
        if en_iyi is None or kabul_pso["min_aciklik_m"] > en_iyi["kabul"]["min_aciklik_m"]:
            en_iyi = aday
        if kabul_pso["kabul_edildi"]:
            return aday
    en_iyi["best_attempt_no"] = int(en_iyi["attempts"])
    en_iyi["attempts"] = int(max_deneme)
    en_iyi["opt_time_s"] = toplam_opt_sure
    en_iyi["safety_time_s"] = toplam_guv_sure
    en_iyi["total_time_s"] = toplam_opt_sure + toplam_guv_sure
    return en_iyi


def run_multi_seed(n_seeds: int = 30, results_dir: str = None):
    if results_dir is None:
        results_dir = os.path.join(ROOT, "results")
    os.makedirs(results_dir, exist_ok=True)

    rows = []
    for seed in range(n_seeds):
        np.random.seed(seed)
        wps_pso, _, t_pso = sim.pso_calistir(n_wp=6, n_parcacik=60, n_iter=120)
        P_pso = sim.cokgen_ornekle(wps_pso, n_ornek=150)
        m_pso = sim.metrik_hesapla(P_pso, ham_waypointler=wps_pso)
        kabul_pso = sim.guvenlik_kabul_kontrolu(wps_pso, bspline=False)

        res_pso_fb = _pso_guvenli_rota_uret(tohum=seed, max_deneme=4)
        # Adil kıyas: PSO, hibritin L-BFGS-B aşamasıyla aynı 3.72 m payla optimize edilir; kabul eşiği yine 3.0 m.
        res_pso_eq = _pso_guvenli_rota_uret(tohum=seed, max_deneme=4, optimizasyon_payi=sim.GUVENLIK_PAYI + sim.OPTIMIZASYON_EK_PAYI)
        res_hyb = sim.hibrit_guvenli_rota_uret(tohum=seed, max_deneme=4, zorunlu_kabul=False)
        m_hyb = sim.metrik_hesapla(res_hyb["P"], res_hyb["V"], res_hyb["A"], res_hyb["J"])
        kabul_hyb = res_hyb["kabul"]
        if not kabul_hyb["kabul_edildi"]:
            print(f"[REDDEDİLDİ] seed={seed}: tüm kurtarma denemelerine rağmen min_aciklik={kabul_hyb['min_aciklik_m']:.4f} m < 3.0 m")

        rows.append({
            "seed": seed,
            "pso_length_m": round(float(m_pso["uzunluk_m"]), 3),
            "pso_min_clearance_m": round(float(kabul_pso["min_aciklik_m"]), 4),
            "pso_passed": bool(kabul_pso["kabul_edildi"]),
            "pso_time_s": round(float(t_pso), 4),
            "pso_fb_length_m": round(float(res_pso_fb["m"]["uzunluk_m"]), 3),
            "pso_fb_min_clearance_m": round(float(res_pso_fb["kabul"]["min_aciklik_m"]), 4),
            "pso_fb_passed": bool(res_pso_fb["kabul"]["kabul_edildi"]),
            "pso_fb_attempts": int(res_pso_fb["attempts"]),
            "pso_fb_optimization_time_s": round(float(res_pso_fb["opt_time_s"]), 4),
            "pso_fb_total_pipeline_time_s": round(float(res_pso_fb["total_time_s"]), 4),
            "pso_eq_length_m": round(float(res_pso_eq["m"]["uzunluk_m"]), 3),
            "pso_eq_min_clearance_m": round(float(res_pso_eq["kabul"]["min_aciklik_m"]), 4),
            "pso_eq_passed": bool(res_pso_eq["kabul"]["kabul_edildi"]),
            "pso_eq_attempts": int(res_pso_eq["attempts"]),
            "pso_eq_optimization_time_s": round(float(res_pso_eq["opt_time_s"]), 4),
            "pso_eq_total_pipeline_time_s": round(float(res_pso_eq["total_time_s"]), 4),
            "hybrid_length_m": round(float(m_hyb["uzunluk_m"]), 3),
            "hybrid_min_clearance_m": round(float(kabul_hyb["min_aciklik_m"]), 4),
            "hybrid_passed": bool(kabul_hyb["kabul_edildi"]),
            "hybrid_max_curvature": round(float(m_hyb["maks_egrilik"]), 4),
            "hybrid_attempts": int(res_hyb["deneme_sayisi"]),
            "hybrid_lbfgs_converged": bool((res_hyb.get("lbfgs_meta") or {}).get("success", False)),
            "hybrid_optimization_time_s": round(float(res_hyb["optimization_time_s"]), 4),
            "hybrid_safety_check_time_s": round(float(res_hyb["safety_check_time_s"]), 4),
            "hybrid_total_pipeline_time_s": round(float(res_hyb["total_pipeline_time_s"]), 4),
            "hybrid_time_s": round(float(res_hyb["sure_s"]), 4),
        })

    def _stats(vals):
        arr = np.asarray(vals, dtype=float)
        return {
            "mean": round(float(np.mean(arr)), 4),
            "std": round(float(np.std(arr, ddof=1)), 4),
            "min": round(float(np.min(arr)), 4),
            "max": round(float(np.max(arr)), 4),
        }

    summary = {
        "n_seeds": n_seeds,
        "pso": {
            "pass_rate_pct": round(100.0 * sum(r["pso_passed"] for r in rows) / n_seeds, 2),
            "length_m": _stats([r["pso_length_m"] for r in rows]),
            "min_clearance_m": _stats([r["pso_min_clearance_m"] for r in rows]),
            "time_s": _stats([r["pso_time_s"] for r in rows]),
        },
        "pso_with_fallback": {
            "pass_rate_pct": round(100.0 * sum(r["pso_fb_passed"] for r in rows) / n_seeds, 2),
            "first_attempt_pass_rate_pct": round(100.0 * sum(1 for r in rows if r["pso_fb_passed"] and r["pso_fb_attempts"] == 1) / n_seeds, 2),
            "length_m": _stats([r["pso_fb_length_m"] for r in rows]),
            "min_clearance_m": _stats([r["pso_fb_min_clearance_m"] for r in rows]),
            "optimization_time_s": _stats([r["pso_fb_optimization_time_s"] for r in rows]),
            "total_pipeline_time_s": _stats([r["pso_fb_total_pipeline_time_s"] for r in rows]),
        },
        "pso_same_margin_with_fallback": {
            "pass_rate_pct": round(100.0 * sum(r["pso_eq_passed"] for r in rows) / n_seeds, 2),
            "first_attempt_pass_rate_pct": round(100.0 * sum(1 for r in rows if r["pso_eq_passed"] and r["pso_eq_attempts"] == 1) / n_seeds, 2),
            "length_m": _stats([r["pso_eq_length_m"] for r in rows]),
            "min_clearance_m": _stats([r["pso_eq_min_clearance_m"] for r in rows]),
            "optimization_time_s": _stats([r["pso_eq_optimization_time_s"] for r in rows]),
            "total_pipeline_time_s": _stats([r["pso_eq_total_pipeline_time_s"] for r in rows]),
        },
        "hybrid_with_fallback": {
            "pass_rate_pct": round(100.0 * sum(r["hybrid_passed"] for r in rows) / n_seeds, 2),
            "first_attempt_pass_rate_pct": round(100.0 * sum(1 for r in rows if r["hybrid_passed"] and r["hybrid_attempts"] == 1) / n_seeds, 2),
            "lbfgs_convergence_rate_pct": round(100.0 * sum(r["hybrid_lbfgs_converged"] for r in rows) / n_seeds, 2),
            "length_m": _stats([r["hybrid_length_m"] for r in rows]),
            "min_clearance_m": _stats([r["hybrid_min_clearance_m"] for r in rows]),
            "max_curvature": _stats([r["hybrid_max_curvature"] for r in rows]),
            "optimization_time_s": _stats([r["hybrid_optimization_time_s"] for r in rows]),
            "safety_check_time_s": _stats([r["hybrid_safety_check_time_s"] for r in rows]),
            "total_pipeline_time_s": _stats([r["hybrid_total_pipeline_time_s"] for r in rows]),
            "time_s": _stats([r["hybrid_time_s"] for r in rows]),
        },
    }

    csv_path = os.path.join(results_dir, "multi_seed_trials.csv")
    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)

    json_path = os.path.join(results_dir, "multi_seed_summary.json")
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)

    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return summary


if __name__ == "__main__":
    run_multi_seed(30)
