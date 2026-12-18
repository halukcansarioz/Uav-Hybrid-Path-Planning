"""PSO ve hibrit rotaların enerji tüketimini karşılaştırır (seed 42 + 30 seed + duyarlılık).

Rotalar multi_seed_eval.py ile aynı seed ve aynı kurtarma kuralıyla üretilir.
Çalıştırma: python experiments/enerji_deneyi.py
"""
import csv
import dataclasses
import json
import os
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import enerji_modeli as em
import iha_hibrit_rota_planlama as sim


# Both methods use the same PSO search target; the independent final gate remains 3.0 m.
OPTIMIZATION_CLEARANCE_TARGET_M = sim.GUVENLIK_PAYI + 0.72


# GÖREV: multi_seed_eval'deki kurtarma kuralıyla güvenli PSO rotasının waypointlerini üretir.
def pso_guvenli_waypointler(seed, max_deneme=4):
    """Return a PSO route only when the independent 3.0 m safety gate accepts it."""
    if isinstance(max_deneme, bool) or not isinstance(max_deneme, int) or max_deneme < 1:
        raise ValueError("max_deneme must be a positive integer.")
    best_clearance = -np.inf
    for deneme in range(max_deneme):
        np.random.seed(seed + deneme * 17)
        wps, _, _ = sim.pso_calistir(
            n_wp=6, n_parcacik=60 + deneme * 20, n_iter=120,
            guvenlik_hedefi=OPTIMIZATION_CLEARANCE_TARGET_M,
        )
        kabul = sim.guvenlik_kabul_kontrolu(wps, bspline=False)
        if kabul["kabul_edildi"]:
            return wps
        best_clearance = max(best_clearance, float(kabul["min_aciklik_m"]))
    raise RuntimeError(
        f"PSO energy baseline failed the final {sim.GUVENLIK_PAYI:.2f} m safety gate "
        f"after {max_deneme} attempts (best clearance: {best_clearance:.4f} m)."
    )


# GÖREV: Verilen rota çiftleri için iki yöntemin enerjisini ve farkını özetler.
def hibrit_guvenli_rota(seed):
    """Build a hybrid route with the same PSO target and mandatory final safety gate."""
    result = sim.hibrit_guvenli_rota_uret(
        tohum=seed,
        pso_guvenlik_hedefi=OPTIMIZATION_CLEARANCE_TARGET_M,
        zorunlu_kabul=True,
    )
    if not result.get("kabul", {}).get("kabul_edildi", False):
        raise RuntimeError(f"Hybrid energy route for seed={seed} did not pass the final safety gate.")
    return result


def ozetle(rotalar, p):
    e_pso = np.array([em.cokgen_enerjisi(w, p)["enerji_J"] for w, _ in rotalar]) / 1000
    e_hib = np.array([em.bspline_enerjisi(q, p)["enerji_J"] for _, q in rotalar]) / 1000
    return {
        "pso_kJ_ort": float(e_pso.mean()), "pso_kJ_ss": float(e_pso.std(ddof=1)),
        "hibrit_kJ_ort": float(e_hib.mean()), "hibrit_kJ_ss": float(e_hib.std(ddof=1)),
        "tasarruf_yuzde": float(100 * (1 - e_hib.mean() / e_pso.mean())),
        "hibritin_daha_az_harcadigi": int((e_hib < e_pso).sum()), "n": len(rotalar),
    }


def main(n_seeds=30):
    if isinstance(n_seeds, bool) or not isinstance(n_seeds, int) or n_seeds < 2:
        raise ValueError("n_seeds must be an integer >= 2.")
    out = os.path.join(ROOT, "results")
    os.makedirs(out, exist_ok=True)
    p = em.EnerjiParametreleri()

    # 1) Tekil senaryo (seed = 42): aynı PSO taslağı, yumuşatmadan önce ve sonra
    r42 = hibrit_guvenli_rota(42)
    tekil = {"pso": em.cokgen_enerjisi(r42["wps_pso"], p), "hibrit": em.bspline_enerjisi(r42["Q"], p)}

    # 2) 30 seed: iki yöntem aynı 3.72 m PSO hedefini ve aynı 3.0 m son kabul kapısını kullanır.
    rotalar, satirlar = [], []
    for seed in range(n_seeds):
        wps = pso_guvenli_waypointler(seed)
        kabul_pso = sim.guvenlik_kabul_kontrolu(wps, bspline=False)
        res_hibrit = hibrit_guvenli_rota(seed)
        Q = res_hibrit["Q"]
        kabul_hibrit = res_hibrit["kabul"]
        if not kabul_pso.get("kabul_edildi") or not kabul_hibrit.get("kabul_edildi"):
            raise RuntimeError(f"Unsafe energy-comparison route encountered at seed={seed}.")
        rotalar.append((wps, Q))
        a, b = em.cokgen_enerjisi(wps, p), em.bspline_enerjisi(Q, p)
        satirlar.append({
            "seed": seed,
            "optimization_clearance_target_m": OPTIMIZATION_CLEARANCE_TARGET_M,
            "final_safety_margin_m": sim.GUVENLIK_PAYI,
            "pso_safety_passed": bool(kabul_pso["kabul_edildi"]),
            "pso_min_clearance_m": round(float(kabul_pso["min_aciklik_m"]), 4),
            "hybrid_safety_passed": bool(kabul_hibrit["kabul_edildi"]),
            "hybrid_min_clearance_m": round(float(kabul_hibrit["min_aciklik_m"]), 4),
            **{f"pso_{k}": round(v, 3) for k, v in a.items()},
            **{f"hibrit_{k}": round(v, 3) for k, v in b.items()},
        })
        print(seed, round(a["enerji_J"]), round(b["enerji_J"]), flush=True)

    # 3) Duyarlılık: sonuç, varsayılan parametrelere bağlı mı?
    duyarlilik = []
    for ad, degisim in [("Varsayılan", {}), ("Seyir hızı 6 m/s", {"v_seyir": 6.0}),
                        ("Seyir hızı 14 m/s", {"v_seyir": 14.0}),
                        ("Köşe payı 0,25 m", {"kose_payi": 0.25}), ("Köşe payı 1,0 m", {"kose_payi": 1.0}),
                        ("İvme sınırı 2 m/s²", {"a_max": 2.0}), ("İvme sınırı 6 m/s²", {"a_max": 6.0})]:
        duyarlilik.append({"durum": ad, **ozetle(rotalar, dataclasses.replace(p, **degisim))})

    ozet = {
        "parametreler": dataclasses.asdict(p),
        "deney_tasarimi": {
            "n_seeds": n_seeds,
            "optimization_clearance_target_m": OPTIMIZATION_CLEARANCE_TARGET_M,
            "final_safety_margin_m": sim.GUVENLIK_PAYI,
            "all_routes_passed_final_safety_gate": all(
                row["pso_safety_passed"] and row["hybrid_safety_passed"] for row in satirlar
            ),
        },
        "seed_42": tekil,
        "cok_seed": duyarlilik[0],
        "duyarlilik": duyarlilik,
    }
    with open(os.path.join(out, "enerji_summary.json"), "w", encoding="utf-8") as f:
        json.dump(ozet, f, ensure_ascii=False, indent=2)
    with open(os.path.join(out, "enerji_trials.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(satirlar[0]))
        w.writeheader()
        w.writerows(satirlar)
    print(json.dumps(ozet, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
