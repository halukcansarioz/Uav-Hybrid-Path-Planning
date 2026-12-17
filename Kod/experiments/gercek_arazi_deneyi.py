"""Gerçek arazi (USGS DEM) üzerinde Sadece Gradyan / Sadece PSO / Hibrit karşılaştırması, 30 seed.

Çalıştırma: python experiments/gercek_arazi_deneyi.py
Çıktılar: results/gercek_arazi_summary.json, results/gercek_arazi_trials.csv, results/figures/fig5_gercek_arazi.png
"""
import csv
import json
import os
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import gercek_arazi as g


# GÖREV: Üç rotayı gerçek arazi haritası ve yükseklik kesiti üzerinde çizer.
def sekil_ciz(rotalar, yol):
    fig, (a, b) = plt.subplots(1, 2, figsize=(13, 5.2), gridspec_kw={"width_ratios": [1.15, 1]})
    im = a.imshow(g.YUKSEKLIK * 1000, origin="lower", extent=[0, g.X_MAX, 0, g.Y_MAX], cmap="gist_earth")
    fig.colorbar(im, ax=a, label="Arazi yüksekliği (m)", shrink=0.8)
    for ad, P, renk, cizgi in rotalar:
        a.plot(P[:, 0], P[:, 1], cizgi, color=renk, lw=2.2, label=ad)
    a.plot(*g.BASLANGIC[:2], "o", color="white", mec="black", ms=9)
    a.plot(*g.HEDEF[:2], "*", color="white", mec="black", ms=15)
    a.set(xlabel="Doğu (km)", ylabel="Kuzey (km)", title="Gerçek arazi üzerinde rotalar (seed = 0)")
    a.legend(loc="upper right", fontsize=8)
    ad, P, renk, _ = rotalar[-1]
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P[:, :2], axis=0), axis=1))]
    z = g.arazi(P[:, 0], P[:, 1]) * 1000
    b.fill_between(s, 200, z, color="#8d7b68", label="Arazi")
    b.plot(s, z + g.PAY * 1000, ":", color="#b91c1c", label="Arazi + 50 m güvenlik sınırı")
    b.plot(s, P[:, 2] * 1000, color=renk, lw=2, label="Hibrit rota irtifası")
    b.axhline(g.TAVAN * 1000, color="gray", ls="--", lw=1, label="Uçuş tavanı (900 m)")
    b.set(xlabel="Rota boyunca mesafe (km)", ylabel="İrtifa (m)", ylim=(200, 1080), title="Hibrit rotanın yükseklik kesiti")
    b.legend(loc="upper left", fontsize=8, ncol=2)
    fig.tight_layout()
    fig.savefig(yol, dpi=160)
    plt.close(fig)


# GÖREV: Bir yöntemin denemelerini özetler. Uzunluk yalnızca güvenli rotalar üzerinden hesaplanır.
def ozet(sonuclar):
    ok = [r for r in sonuclar if r["guvenli"]]
    L = np.array([g.uzunluk(r["P"]) for r in ok])
    out = {"n": len(sonuclar), "basarili": len(ok),
           "ilk_denemede_basarili": sum(r["guvenli"] and r["deneme"] == 1 for r in sonuclar),
           "sure_s_ort": float(np.mean([r["sure_s"] for r in sonuclar]))}
    if len(L):
        out.update(uzunluk_km_ort=float(L.mean()), uzunluk_km_ss=float(L.std(ddof=1)) if len(L) > 1 else 0.0,
                   uzunluk_km_min=float(L.min()), uzunluk_km_max=float(L.max()))
    return out


def main(n_seeds=30):
    out = os.path.join(ROOT, "results")
    grad = g.coz("gradyan")
    pso, hib, satirlar = [], [], []
    for seed in range(n_seeds):
        p, h = g.coz("pso", seed), g.coz("hibrit", seed)
        pso.append(p)
        hib.append(h)
        satirlar.append({"seed": seed,
                         **{f"{k}_{m}": v for k, r in (("pso", p), ("hibrit", h)) for m, v in (
                             ("guvenli", r["guvenli"]), ("deneme", r["deneme"]),
                             ("uzunluk_km", round(g.uzunluk(r["P"]), 3)),
                             ("min_aciklik_m", round(g.min_aciklik(r["P"]) * 1000, 1)),
                             ("sure_s", round(r["sure_s"], 2)))}})
        print(satirlar[-1], flush=True)
    S = {"veri": "USGS DEM, Jacksboro fayı, Tennessee (matplotlib jacksboro_fault_dem.npz)",
         "guvenlik_payi_m": g.PAY * 1000, "tavan_m": g.TAVAN * 1000,
         "gradyan": {"guvenli": bool(grad["guvenli"]), "uzunluk_km": g.uzunluk(grad["P"]),
                     "min_aciklik_m": g.min_aciklik(grad["P"]) * 1000, "sure_s": grad["sure_s"]},
         "pso": ozet(pso), "hibrit": ozet(hib)}
    with open(os.path.join(out, "gercek_arazi_summary.json"), "w", encoding="utf-8") as f:
        json.dump(S, f, ensure_ascii=False, indent=2)
    with open(os.path.join(out, "gercek_arazi_trials.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(satirlar[0]))
        w.writeheader()
        w.writerows(satirlar)
    sekil_ciz([("Sadece gradyan (araziye çarpıyor)", grad["P"], "#dc2626", "--"),
               ("Sadece PSO", pso[0]["P"], "#f59e0b", "-"),
               ("Hibrit (PSO + L-BFGS-B)", hib[0]["P"], "#2563eb", "-")],
              os.path.join(out, "figures", "fig5_gercek_arazi.png"))
    print(json.dumps(S, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
