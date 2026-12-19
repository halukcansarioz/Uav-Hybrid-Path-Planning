"""L-BFGS-B iterasyon bütçesi deneyi (30 seed): çalışma süresi ↔ rota kalitesi ↔ güvenlik payı.
Soru: Hibrit yöntemin PSO'ya göre ek süresi, L-BFGS-B iterasyon üst sınırı düşürülerek azaltılabilir mi?
Her seed için aynı PSO taslağı (deneme 0, w_obs=28) farklı maxiter değerleriyle rafine edilir; yalnızca
güvenlik kapısını ilk denemede geçenler "güvenli" sayılır (kurtarma yok; bütçenin etkisini saf ölçmek için).
Çalıştırma: python experiments/iterasyon_butcesi_deneyi.py
"""
import csv
import json
import multiprocessing as mp
import os
import sys
import time

import numpy as np
from scipy.interpolate import BSpline

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
import iha_hibrit_rota_planlama as sim

BUTCELER = [5, 10, 20, 40, 80, 2000]


# GÖREV: Bir seed için PSO taslağını bir kez üretip her iterasyon bütçesiyle rafine eder ve süre/uzunluk/açıklık ölçer.
def seed_isle(seed):
    np.random.seed(seed)
    t0 = time.perf_counter()
    wps, _, _ = sim.pso_calistir(n_wp=6, n_parcacik=60, n_iter=120, guvenlik_hedefi=sim.GUVENLIK_PAYI + 0.72)
    t_pso = time.perf_counter() - t0
    ctrl = sim.cokgen_ornekle(wps, n_ornek=20)
    satirlar = []
    for b in BUTCELER:
        t1 = time.perf_counter()
        Q = sim.gradyan_bspline_optimize_et(ctrl, engel_agirlik=28.0, yontem="lbfgs", maxiter_lbfgs=b)[0]
        t_l = time.perf_counter() - t1
        k = sim.guvenlik_kabul_kontrolu(Q, bspline=True)
        dug = np.r_[np.zeros(3), np.linspace(0, 1, len(Q) - 2), np.ones(3)]
        P = BSpline(dug, np.asarray(Q), 3)(np.linspace(0, 1, 6000))
        uz = float(np.sum(np.linalg.norm(np.diff(P, axis=0), axis=1)))
        satirlar.append({"seed": seed, "maxiter": b, "pso_s": t_pso, "lbfgs_s": t_l, "uzunluk_m": uz,
                         "min_aciklik_m": k["min_aciklik_m"], "guvenli": bool(k["kabul_edildi"])})
    return satirlar


def main(n_seeds=30):
    with mp.Pool(min(4, mp.cpu_count())) as pool:
        tum = [r for s in pool.map(seed_isle, range(n_seeds)) for r in s]
    out = os.path.join(ROOT, "results")
    with open(os.path.join(out, "iterasyon_butcesi_trials.csv"), "w", newline="", encoding="utf-8") as f:
        wr = csv.DictWriter(f, fieldnames=list(tum[0].keys()))
        wr.writeheader()
        wr.writerows(tum)
    ozet = {"n_seed": n_seeds, "pso_s_ort": float(np.mean([r["pso_s"] for r in tum if r["maxiter"] == BUTCELER[0]])), "butceler": {}}
    for b in BUTCELER:
        r = [x for x in tum if x["maxiter"] == b]
        g = lambda k: np.array([x[k] for x in r], dtype=float)
        ozet["butceler"][str(b)] = {"lbfgs_s_ort": float(g("lbfgs_s").mean()), "uzunluk_m_ort": float(np.nanmean(g("uzunluk_m"))),
                                    "min_aciklik_m_ort": float(g("min_aciklik_m").mean()), "guvenli": int(sum(x["guvenli"] for x in r))}
    with open(os.path.join(out, "iterasyon_butcesi_summary.json"), "w", encoding="utf-8") as f:
        json.dump(ozet, f, indent=2, ensure_ascii=False)
    print(f"PSO ort {ozet['pso_s_ort']:.2f} s")
    for b, v in ozet["butceler"].items():
        print(f"maxiter={b:>5}: L-BFGS {v['lbfgs_s_ort']:.2f}s  uzunluk {v['uzunluk_m_ort']:.2f}m  açıklık {v['min_aciklik_m_ort']:.3f}m  güvenli {v['guvenli']}/{n_seeds}")


if __name__ == "__main__":
    main()
