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


# GÖREV: multi_seed_eval'deki kurtarma kuralıyla güvenli PSO rotasının waypointlerini üretir.
def pso_guvenli_waypointler(seed, max_deneme=4):
    """PSO taban çizgisini aynı 3,72 m hedef ve 60/80/100/120 parçacıkla dener.

    Güvenli rota bulunamazsa güvensiz en-iyi adayı enerji karşılaştırmasına sokmaz.
    """
    if isinstance(max_deneme, bool) or not isinstance(max_deneme, int) or max_deneme < 1:
        raise ValueError("max_deneme en az 1 olan bir tam sayı olmalıdır.")

    for deneme in range(max_deneme):
        np.random.seed(seed + deneme * 17)
        wps, _, _ = sim.pso_calistir(
            n_wp=6,
            n_parcacik=60 + deneme * 20,
            n_iter=120,
            guvenlik_hedefi=sim.GUVENLIK_PAYI + 0.72,
        )
        kabul = sim.guvenlik_kabul_kontrolu(wps, bspline=False)
        if kabul["kabul_edildi"]:
            return wps

    raise RuntimeError(
        f"PSO seed={seed}: {max_deneme} denemede güvenli rota üretilemedi; "
        "enerji karşılaştırması durduruldu."
    )


# GÖREV: Verilen rota çiftleri için iki yöntemin enerjisini ve farkını özetler.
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
    out = os.path.join(ROOT, "results")
    p = em.EnerjiParametreleri()

    # 1) Tekil senaryo (seed = 42): aynı PSO taslağı, yumuşatmadan önce ve sonra
    r42 = sim.hibrit_guvenli_rota_uret(tohum=42)
    tekil = {"pso": em.cokgen_enerjisi(r42["wps_pso"], p), "hibrit": em.bspline_enerjisi(r42["Q"], p)}

    # 2) 30 seed: güvenli PSO rotası ile güvenli hibrit rota
    rotalar, satirlar = [], []
    for seed in range(n_seeds):
        wps = pso_guvenli_waypointler(seed)
        hibrit = sim.hibrit_guvenli_rota_uret(
            tohum=seed,
            max_deneme=4,
            pso_guvenlik_hedefi=sim.GUVENLIK_PAYI + 0.72,
            zorunlu_kabul=True,
        )
        if not hibrit["kabul"]["kabul_edildi"]:
            raise RuntimeError(
                f"Hibrit seed={seed}: güvenlik kabulü başarısız; enerji karşılaştırması durduruldu."
            )
        Q = hibrit["Q"]
        rotalar.append((wps, Q))
        a, b = em.cokgen_enerjisi(wps, p), em.bspline_enerjisi(Q, p)
        satirlar.append({"seed": seed,
                         **{f"pso_{k}": round(v, 3) for k, v in a.items()},
                         **{f"hibrit_{k}": round(v, 3) for k, v in b.items()}})
        print(seed, round(a["enerji_J"]), round(b["enerji_J"]), flush=True)

    # 3) Duyarlılık: sonuç, varsayılan parametrelere bağlı mı?
    duyarlilik = []
    for ad, degisim in [("Varsayılan", {}), ("Seyir hızı 6 m/s", {"v_seyir": 6.0}),
                        ("Seyir hızı 14 m/s", {"v_seyir": 14.0}),
                        ("Köşe payı 0,25 m", {"kose_payi": 0.25}), ("Köşe payı 1,0 m", {"kose_payi": 1.0}),
                        ("İvme sınırı 2 m/s²", {"a_max": 2.0}), ("İvme sınırı 6 m/s²", {"a_max": 6.0})]:
        duyarlilik.append({"durum": ad, **ozetle(rotalar, dataclasses.replace(p, **degisim))})

    ozet = {"parametreler": dataclasses.asdict(p), "seed_42": tekil,
            "cok_seed": duyarlilik[0], "duyarlilik": duyarlilik}
    with open(os.path.join(out, "enerji_summary.json"), "w", encoding="utf-8") as f:
        json.dump(ozet, f, ensure_ascii=False, indent=2)
    with open(os.path.join(out, "enerji_trials.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(satirlar[0]))
        w.writeheader()
        w.writerows(satirlar)
    print(json.dumps(ozet, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
