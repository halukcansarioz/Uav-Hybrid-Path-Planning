"""Rüzgâr farkındalıklı hibrit optimizasyon deneyi (30 seed × 6 rüzgâr koşulu).

Karşılaştırma (aynı PSO taslağı, aynı güvenlik kapısı ve kurtarma kuralı):
  (A) Rüzgârsız hibrit : L-BFGS-B amaç fonksiyonunda uzunluk terimi Σ‖Δp‖ (önceki tüm sonuçlar)
  (B) Rüzgârlı hibrit  : uzunluk terimi yerine sabit hava hızında rüzgârlı uçuş süresi (V_hava·Σt_i)
Her iki rota da AYNI rüzgâr altında aynı modelle değerlendirilir: uçuş süresi ve basit enerji
(E = P0·t + m·g·tırmanış/η). Rüzgâr yataydır; sabit ya da yükseklikle (z/10)^α büyür. Model basitleştirilmiştir.
Çalıştırma: python experiments/ruzgar_deneyi.py
"""
import csv
import json
import multiprocessing as mp
import os
import sys

import numpy as np
from scipy.interpolate import BSpline

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import enerji_modeli as em
import iha_hibrit_rota_planlama as sim

V_HAVA = 10.0  # Sabit hava hızı (m/s)
# Rüzgâr vektörü = rüzgârın ESTİĞİ yön (m/s). Görev yönü kuzeydoğudur (5,5)→(95,95).
Z_REF = 10.0  # Rüzgârın tanımlandığı referans yükseklik (m)
r2 = np.sqrt(2.0)
# ad -> (rüzgâr vektörü [referans yükseklikte], kesme üssü α); W(z) = w · (z/10)^α
KOSULLAR = {
    "sabit_arkadan_5": ((5 / r2, 5 / r2, 0.0), 0.0),          # kuyruk rüzgârı, yükseklikten bağımsız
    "sabit_karsidan_5": ((-5 / r2, -5 / r2, 0.0), 0.0),       # karşı rüzgâr
    "sabit_yandan_5": ((-5 / r2, 5 / r2, 0.0), 0.0),          # yan rüzgâr
    "kesmeli_arkadan_4": ((4 / r2, 4 / r2, 0.0), 0.3),        # 10 m'de 4 m/s, 40 m'de ≈6 m/s
    "kesmeli_karsidan_4": ((-4 / r2, -4 / r2, 0.0), 0.3),
    "kesmeli_yandan_4": ((-4 / r2, 4 / r2, 0.0), 0.3),
}


# GÖREV: Verilen B-spline rotasının sabit hava hızı ve sabit rüzgârda uçuş süresi ve basit enerjisi.
def ruzgarli_degerlendir(Q, w, alfa=0.0, p=em.EnerjiParametreleri(), n=6000, derece=3):
    """Sabit hava hızı ve yükseklik profilli rüzgâr altında rota süresi/enerjisini hesaplar."""
    Q = np.asarray(Q, dtype=float)
    if Q.ndim != 2 or Q.shape[1] != 3 or Q.shape[0] < 2 or not np.all(np.isfinite(Q)):
        raise ValueError("Q en az iki adet sonlu 3B kontrol noktası içermelidir.")
    if isinstance(n, (bool, np.bool_)) or not isinstance(n, (int, np.integer)) or n < 2:
        raise ValueError("n en az 2 olan bir tam sayı olmalıdır.")
    if isinstance(derece, (bool, np.bool_)) or not isinstance(derece, (int, np.integer)) or derece < 1 or Q.shape[0] < derece + 1:
        raise ValueError("B-spline derecesi kontrol noktası sayısıyla uyumlu pozitif bir tam sayı olmalıdır.")
    w = np.asarray(w, dtype=float)
    if w.shape != (3,) or not np.all(np.isfinite(w)):
        raise ValueError("Rüzgâr [wx, wy, wz] biçiminde üç sonlu bileşen içermelidir.")
    try:
        shear = float(alfa)
        z_ref = float(Z_REF)
        v_air = float(V_HAVA)
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError("Rüzgâr kesmesi, referans yüksekliği ve hava hızı sayısal olmalıdır.") from exc
    if (isinstance(alfa, (bool, np.bool_)) or not np.isfinite(shear)
            or not np.isfinite(z_ref) or z_ref <= 0.0
            or not np.isfinite(v_air) or v_air <= 0.0):
        raise ValueError("Rüzgâr kesmesi sonlu; referans yüksekliği ve hava hızı pozitif/sonlu olmalıdır.")
    k = len(Q)
    dugum = np.r_[np.zeros(derece), np.linspace(0, 1, k - derece + 1), np.ones(derece)]
    P = BSpline(dugum, Q, derece)(np.linspace(0, 1, n))
    dP = np.diff(P, axis=0)
    zm = np.maximum(0.5 * (P[:-1, 2] + P[1:, 2]), 1.0)
    with np.errstate(over="ignore", invalid="ignore", divide="ignore"):
        W = w[None, :] * ((zm / z_ref) ** shear)[:, None]
    if not np.all(np.isfinite(W)):
        raise ValueError("Rüzgâr profili sonlu değerler üretmelidir.")
    wind_speed = np.linalg.norm(W, axis=1)
    # (Va-|W|)(Va+|W|), Va²-|W|² ifadesinden daha kararlıdır.
    K = (v_air - wind_speed) * (v_air + wind_speed)
    if not np.all(np.isfinite(K)) or np.any(K <= 0.0):
        raise ValueError("Her örnekte rüzgâr hızı hava hızından küçük olmalıdır (V_hava² − |W|² > 0).")
    q = np.sum(dP * W, axis=1)
    ds2 = np.sum(dP ** 2, axis=1)
    S = np.sqrt(q ** 2 + K * ds2)
    # İşaretli q = W·Δp yönüne göre kararlı eşdeğer ifadeyi seç:
    # kuyruk rüzgârında ds²/(S+q), karşı rüzgârında (S-q)/K.
    # Sıfır uzunluklu örnek aralıkları sıfır süre alır (0/0 üretmez).
    t = np.zeros_like(ds2)
    tailwind = q >= 0.0
    tailwind_denominator = S + q
    np.divide(
        ds2, tailwind_denominator, out=t,
        where=tailwind & (tailwind_denominator > 0.0),
    )
    headwind = ~tailwind
    t[headwind] = (S[headwind] - q[headwind]) / K[headwind]
    sure = float(t.sum())
    tirmanis = float(np.sum(np.clip(np.diff(P[:, 2]), 0, None)))
    enerji = p.p0 * sure + p.kutle * p.g * tirmanis / p.verim
    return {"sure_s": sure, "enerji_J": enerji, "uzunluk_m": float(np.sum(np.linalg.norm(dP, axis=1)))}


# GÖREV: Bir seed için PSO taslaklarını (deneme başına) önbelleğe alıp iki hibriti üretir.
def seed_isle(args):
    seed, = args
    pso_cache = {}

    def uret(w, alfa=0.0):
        for deneme in range(4):
            if deneme not in pso_cache:
                np.random.seed(seed + deneme * 17)
                wps, _, _ = sim.pso_calistir(n_wp=6, n_parcacik=60 + deneme * 20, n_iter=120,
                                             guvenlik_hedefi=sim.GUVENLIK_PAYI + 0.72)
                pso_cache[deneme] = wps
            w_obs = 28.0 if deneme == 0 else max(28.0 * 2.0 ** deneme, 28.0 * 1.5 ** (deneme - 1))
            ctrl = sim.cokgen_ornekle(pso_cache[deneme], n_ornek=20)
            Q = sim.gradyan_bspline_optimize_et(ctrl, engel_agirlik=w_obs, yontem="lbfgs",
                                                ruzgar=w, ucus_hizi=V_HAVA, ruzgar_kesme=alfa, ruzgar_z_ref=Z_REF)[0]
            kabul = sim.guvenlik_kabul_kontrolu(Q, bspline=True)
            if kabul["kabul_edildi"]:
                return Q, kabul
        return Q, kabul

    satirlar = []
    Q_a, kabul_a = uret(None)
    for ad, (w, alfa) in KOSULLAR.items():
        Q_b, kabul_b = uret(w, alfa)
        ea, eb = ruzgarli_degerlendir(Q_a, w, alfa), ruzgarli_degerlendir(Q_b, w, alfa)
        satirlar.append({
            "seed": seed, "kosul": ad,
            "A_sure_s": ea["sure_s"], "B_sure_s": eb["sure_s"],
            "A_enerji_J": ea["enerji_J"], "B_enerji_J": eb["enerji_J"],
            "A_uzunluk_m": ea["uzunluk_m"], "B_uzunluk_m": eb["uzunluk_m"],
            "A_min_aciklik_m": kabul_a["min_aciklik_m"], "B_min_aciklik_m": kabul_b["min_aciklik_m"],
            "A_guvenli": bool(kabul_a["kabul_edildi"]), "B_guvenli": bool(kabul_b["kabul_edildi"]),
        })
    return satirlar


def main(n_seeds=30):
    with mp.Pool(min(4, mp.cpu_count())) as pool:
        tum = [r for s in pool.map(seed_isle, [(s,) for s in range(n_seeds)]) for r in s]
    out = os.path.join(ROOT, "results")
    with open(os.path.join(out, "ruzgar_trials.csv"), "w", newline="", encoding="utf-8") as f:
        wr = csv.DictWriter(f, fieldnames=list(tum[0].keys()))
        wr.writeheader()
        wr.writerows(tum)
    ozet = {"hava_hizi_ms": V_HAVA, "n_seed": n_seeds, "kosullar": {}}
    for ad in KOSULLAR:
        r = [x for x in tum if x["kosul"] == ad]
        g = lambda k: np.array([x[k] for x in r], dtype=float)
        d_sure = g("B_sure_s") - g("A_sure_s")
        d_en = (g("B_enerji_J") - g("A_enerji_J")) / 1000
        ozet["kosullar"][ad] = {
            "ruzgar_ms_z10": [round(float(v), 4) for v in KOSULLAR[ad][0]], "kesme_alfa": KOSULLAR[ad][1],
            "A_sure_s_ort": float(g("A_sure_s").mean()), "B_sure_s_ort": float(g("B_sure_s").mean()),
            "sure_farki_s_ort": float(d_sure.mean()),
            "sure_farki_yuzde": float(100 * d_sure.mean() / g("A_sure_s").mean()),
            "sure_farki_ss": float(d_sure.std(ddof=1)),
            "A_enerji_kJ_ort": float(g("A_enerji_J").mean() / 1000), "B_enerji_kJ_ort": float(g("B_enerji_J").mean() / 1000),
            "enerji_farki_kJ_ort": float(d_en.mean()),
            "B_daha_kisa_sure_seed_sayisi": int((d_sure < 0).sum()),
            "A_guvenli": int(sum(x["A_guvenli"] for x in r)), "B_guvenli": int(sum(x["B_guvenli"] for x in r)),
            "A_uzunluk_m_ort": float(g("A_uzunluk_m").mean()), "B_uzunluk_m_ort": float(g("B_uzunluk_m").mean()),
        }
    with open(os.path.join(out, "ruzgar_summary.json"), "w", encoding="utf-8") as f:
        json.dump(ozet, f, indent=2, ensure_ascii=False)
    for ad, v in ozet["kosullar"].items():
        print(f"{ad:22s} süre A={v['A_sure_s_ort']:.2f}s B={v['B_sure_s_ort']:.2f}s Δ={v['sure_farki_s_ort']:+.3f}s "
              f"({v['sure_farki_yuzde']:+.2f}%)  güvenli A/B={v['A_guvenli']}/{v['B_guvenli']}  B<A: {v['B_daha_kisa_sure_seed_sayisi']}")


if __name__ == "__main__":
    main()
