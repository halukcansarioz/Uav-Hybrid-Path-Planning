"""Canlı Open-Meteo hava durumu verisiyle iterasyonlu hibrit rota deneyi.

Özellikler:
1. Open-Meteo API üzerinden (API anahtarı gerekmez) canlı sıcaklık, basınç,
   nem, yağış, rüzgâr hızı/yönü ve rakım verisi çeker (`--offline` ile ağsız çalışır).
2. `Kod/iha_hibrit_rota_planlama.py` içindeki PSO + kübik B-spline + L-BFGS-B
   akışını iterasyonlu olarak çalıştırır ve her iterasyonda maliyet, rota
   uzunluğu, minimum engel açıklığı ve güvenlik kabul durumunu kaydeder.
3. Canlı rüzgâr vektörünü ve ideal gaz yasasıyla hesaplanan hava yoğunluğunu
   kullanarak basitleştirilmiş rüzgâr etkili uçuş süresi ve enerji tahmini üretir.

Kapsam notu: Rüzgâr etkili hesaplama ana optimizasyon amaç fonksiyonunun parçası
değildir; karşılaştırmalı son-değerlendirme modelidir ve gerçek uçuş testi
veya aerodinamik sürükleme doğrulaması yerine geçmez.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
import urllib.error
import urllib.request
from pathlib import Path

import numpy as np
import time
from scipy.interpolate import BSpline
from scipy.optimize import minimize

KOD_DIZINI = Path(__file__).resolve().parents[1]
if str(KOD_DIZINI) not in sys.path:
    sys.path.insert(0, str(KOD_DIZINI))

import enerji_modeli as em
import iha_hibrit_rota_planlama as sim

DEFAULT_LAT = 40.8222  # Kocaeli Üniversitesi (İzmit)
DEFAULT_LON = 29.9219
DEFAULT_OUT = KOD_DIZINI / "results" / "canli_hava_iterasyon_summary.json"
USER_AGENT = "Uav-Hybrid-Path-Planning/1.0 (https://github.com/halukcansarioz/Uav-Hybrid-Path-Planning)"
R_DRY_AIR = 287.058  # J/(kg*K)


def hava_yogunlugu_hesapla(sicaklik_c: float, basinc_hpa: float) -> float:
    """İdeal gaz yasasıyla kuru hava yoğunluğunu (kg/m³) hesaplar."""
    basinc_pa = float(basinc_hpa) * 100.0
    sicaklik_k = float(sicaklik_c) + 273.15
    if sicaklik_k <= 0.0 or basinc_pa <= 0.0:
        raise ValueError("Sıcaklık (> -273.15 C) ve basınç (> 0 hPa) geçerli olmalıdır.")
    return float(basinc_pa / (R_DRY_AIR * sicaklik_k))


def ruzgar_vektoru_hesapla(ruzgar_hizi_ms: float, meteorolojik_yon_derece: float) -> np.ndarray:
    """Meteorolojik 'estigi yön' bilgisini (+x doğu, +y kuzey) 'gittiği yön' vektörüne çevirir."""
    yon_gidis_rad = math.radians((float(meteorolojik_yon_derece) + 180.0) % 360.0)
    wx = float(ruzgar_hizi_ms) * math.sin(yon_gidis_rad)
    wy = float(ruzgar_hizi_ms) * math.cos(yon_gidis_rad)
    return np.array([wx, wy], dtype=float)


def canli_hava_durumu_cek(lat: float = DEFAULT_LAT, lon: float = DEFAULT_LON, timeout_s: float = 10.0) -> dict:
    """Open-Meteo API üzerinden canlı hava durumu verisi çeker."""
    url = (
        "https://api.open-meteo.com/v1/forecast"
        f"?latitude={lat:.4f}&longitude={lon:.4f}"
        "&current=temperature_2m,relative_humidity_2m,precipitation,surface_pressure,wind_speed_10m,wind_direction_10m"
        "&wind_speed_unit=ms"
    )
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=timeout_s) as resp:
        raw = json.loads(resp.read().decode("utf-8"))
    cur = raw["current"]
    hava = {
        "kaynak": "open-meteo-live",
        "url": url,
        "zaman_utc": cur["time"],
        "enlem": float(raw["latitude"]),
        "boylam": float(raw["longitude"]),
        "rakim_m": float(raw["elevation"]),
        "sicaklik_c": float(cur["temperature_2m"]),
        "bagil_nem_yuzde": float(cur["relative_humidity_2m"]),
        "yagis_mm": float(cur["precipitation"]),
        "basinc_hpa": float(cur["surface_pressure"]),
        "ruzgar_hizi_ms": float(cur["wind_speed_10m"]),
        "ruzgar_yonu_derece": float(cur["wind_direction_10m"]),
    }
    hava["hava_yogunlugu_kg_m3"] = round(hava_yogunlugu_hesapla(hava["sicaklik_c"], hava["basinc_hpa"]), 4)
    return hava


def varsayilan_cevrimdisi_hava() -> dict:
    """Ağ erişimi olmadığında veya testlerde kullanılan ISA benzeri deterministik referans."""
    sicaklik_c = 15.0
    basinc_hpa = 1013.25
    return {
        "kaynak": "offline-fallback-isa",
        "url": None,
        "zaman_utc": None,
        "enlem": DEFAULT_LAT,
        "boylam": DEFAULT_LON,
        "rakim_m": 0.0,
        "sicaklik_c": sicaklik_c,
        "bagil_nem_yuzde": 50.0,
        "yagis_mm": 0.0,
        "basinc_hpa": basinc_hpa,
        "ruzgar_hizi_ms": 2.0,
        "ruzgar_yonu_derece": 225.0,
        "hava_yogunlugu_kg_m3": round(hava_yogunlugu_hesapla(sicaklik_c, basinc_hpa), 4),
    }


def ruzgar_etkili_rota_degerlendir(
    Q: np.ndarray,
    ruzgar_hizi_ms: float,
    ruzgar_yonu_derece: float,
    p: em.EnerjiParametreleri = em.EnerjiParametreleri(),
    n_ornek: int = 1200,
    derece: int = 3,
) -> dict:
    """B-spline rotasını yatay rüzgâr bileşeni altında basitleştirilmiş modelle değerlendirir."""
    n_ctrl = len(Q)
    dugum = np.concatenate([
        np.zeros(derece),
        np.linspace(0.0, 1.0, n_ctrl - derece + 1),
        np.ones(derece),
    ])
    u = np.linspace(0.0, 1.0, n_ornek)
    spl = BSpline(dugum, Q, derece)
    P = spl(u)
    dP = np.diff(P, axis=0)
    ds = np.linalg.norm(dP, axis=1)
    d_xy = dP[:, :2]
    ds_xy = np.linalg.norm(d_xy, axis=1)
    u_xy = np.divide(d_xy, np.maximum(ds_xy[:, None], 1e-12))

    w_to = ruzgar_vektoru_hesapla(ruzgar_hizi_ms, ruzgar_yonu_derece)
    w_along = u_xy @ w_to  # + tailwind (kuyruk rüzgârı), - headwind (karşı rüzgâr)
    yer_hizi = np.maximum(p.v_seyir + w_along, 0.5)

    sure_s = float(np.sum(ds / yer_hizi))
    tirmanis_m = float(np.sum(np.maximum(dP[:, 2], 0.0)))
    e_sure_j = p.p0 * sure_s
    e_tirmanis_j = p.kutle * p.g * tirmanis_m / p.verim
    enerji_j = e_sure_j + e_tirmanis_j

    durgun_enerji = em.bspline_enerjisi(Q, p=p)
    return {
        "sure_ruzgarli_s": round(sure_s, 3),
        "ort_yer_hizi_ms": round(float(np.sum(ds) / max(sure_s, 1e-9)), 3),
        "ort_ruzgar_bileseni_ms": round(float(np.average(w_along, weights=np.maximum(ds, 1e-9))), 3),
        "enerji_ruzgarli_j": round(enerji_j, 2),
        "enerji_durgun_model_j": round(float(durgun_enerji["enerji_J"]), 2),
        "sure_durgun_model_s": round(float(durgun_enerji["sure_s"]), 3),
    }


def iterasyonlu_hibrit_deney_calistir(
    hava: dict,
    seed: int = 42,
    lbfgs_adimlari: tuple[int, ...] = (0, 25, 100, 300, 1200),
    pso_parcacik: int = 60,
    pso_iter: int = 120,
    engel_agirlik: float = 28.0,
) -> dict:
    """PSO taslağı üzerinden artan L-BFGS-B iterasyonlarında performans gelişimini kaydeder."""
    np.random.seed(seed)
    wps_pso, _, pso_sure = sim.pso_calistir(
        n_parcacik=pso_parcacik,
        n_iter=pso_iter,
        guvenlik_hedefi=sim.GUVENLIK_PAYI + 0.72,
    )
    Q0 = sim.cokgen_ornekle(wps_pso, n_ornek=20)
    B, d1B, d2B, d3B = sim.bspline_matrisleri_olustur(len(Q0), derece=3, n_ornek=150)

    iterasyon_gecmisi = []
    son_Q = Q0
    # Her maxiter değeri aynı PSO kaynaklı Q0 başlangıcından bağımsız çalıştırılır.
    # maxiter=0 satırı, gradyan adımı uygulanmamış PSO taslağını referans olarak verir.
    # Sonraki değerler önceki L-BFGS-B çıktısını devam ettirmez.
    for maxiter in lbfgs_adimlari:
        if maxiter == 0:
            Q_k = Q0.copy()
            opt_sure = 0.0
            # Bu satır bir çözücü çağrısı değildir; bu nedenle success=False,
            # optimizasyon hatası değil, "optimizasyon uygulanmadı" anlamına gelir.
            meta = {"nit": 0, "success": False, "status": -1}
            maliyet, _ = sim.amac_ve_analitik_gradyan(
                Q_k[1:-1].flatten(), B, d1B, d2B, d3B, engel_agirlik=engel_agirlik
            )
        else:
            n_ic = len(Q0) - 2
            lb = np.tile([0.0, 0.0, sim.Z_MIN], n_ic)
            ub = np.tile([100.0, 100.0, sim.Z_MAX], n_ic)
            bounds = list(zip(lb, ub))
            t_opt = time.perf_counter()
            # Her bütçede başlangıç vektörü Q0[1:-1] olarak yeniden verilir.
            # maxiter, gerçek nit sayısının üst sınırıdır; çözücü ftol/gtol ile
            # daha erken durabilir. jac=True analitik gradyanı kullanır.
            res = minimize(
                lambda x: sim.amac_ve_analitik_gradyan(x, B, d1B, d2B, d3B, engel_agirlik=engel_agirlik),
                Q0[1:-1].flatten(),
                method="L-BFGS-B",
                jac=True,
                bounds=bounds,
                options={"maxiter": int(maxiter), "ftol": 1e-9, "gtol": 1e-5, "maxcor": 10},
            )
            opt_sure = time.perf_counter() - t_opt
            Q_k = np.vstack([sim.BASLANGIC, res.x.reshape(n_ic, 3), sim.HEDEF])
            maliyet = float(res.fun)
            meta = {"nit": int(res.nit), "success": bool(res.success), "status": int(res.status)}
        P_k = B @ Q_k
        uzunluk = float(np.sum(np.linalg.norm(np.diff(P_k, axis=0), axis=1)))
        # Her iterasyon bütçesinin geometrik güvenliği optimizasyon yakınsamasından
        # bağımsız ölçülür; kabul koşulu en az 3 m minimum açıklıktır.
        kapi = sim.guvenlik_kabul_kontrolu(Q_k, bspline=True)
        ruzgar_eval = ruzgar_etkili_rota_degerlendir(
            Q_k,
            ruzgar_hizi_ms=hava["ruzgar_hizi_ms"],
            ruzgar_yonu_derece=hava["ruzgar_yonu_derece"],
        )
        iterasyon_gecmisi.append({
            "maxiter": int(maxiter),
            "nit": int(meta.get("nit", 0)),
            "maliyet": round(float(maliyet), 3),
            "uzunluk_m": round(uzunluk, 3),
            "min_aciklik_m": round(float(kapi["min_aciklik_m"]), 4),
            "kabul_3m": bool(kapi["kabul_edildi"]),
            "sure_s": round(float(opt_sure), 3),
            "ruzgar_etkili_sure_s": ruzgar_eval["sure_ruzgarli_s"],
            "ruzgar_etkili_enerji_j": ruzgar_eval["enerji_ruzgarli_j"],
            "ort_yer_hizi_ms": ruzgar_eval["ort_yer_hizi_ms"],
        })
        son_Q = Q_k

    return {
        "kapsam_notu": (
            "Rüzgâr etkili süre/enerji hesabı basitleştirilmiş son-değerlendirme modelidir; "
            "ana optimizasyon amaç fonksiyonunda yer almaz ve gerçek uçuş testi yerine geçmez."
        ),
        "seed": int(seed),
        "pso_suresi_s": round(float(pso_sure), 3),
        "hava_durumu": hava,
        "iterasyon_gecmisi": iterasyon_gecmisi,
        "son_degerlendirme": ruzgar_etkili_rota_degerlendir(
            son_Q,
            ruzgar_hizi_ms=hava["ruzgar_hizi_ms"],
            ruzgar_yonu_derece=hava["ruzgar_yonu_derece"],
        ),
    }


def main():
    parser = argparse.ArgumentParser(description="Canlı hava durumu ve iterasyonlu hibrit rota deneyi")
    parser.add_argument("--lat", type=float, default=DEFAULT_LAT, help="Enlem")
    parser.add_argument("--lon", type=float, default=DEFAULT_LON, help="Boylam")
    parser.add_argument("--seed", type=int, default=42, help="Rastgele tohum")
    parser.add_argument("--offline", action="store_true", help="İnternetten çekmeden çevrimdışı referans kullan")
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT, help="Çıktı JSON yolu")
    args = parser.parse_args()

    if args.offline:
        hava = varsayilan_cevrimdisi_hava()
    else:
        try:
            hava = canli_hava_durumu_cek(lat=args.lat, lon=args.lon)
        except (urllib.error.URLError, TimeoutError, KeyError, json.JSONDecodeError) as exc:
            print(f"UYARI: Canlı hava verisi alınamadı ({exc}); çevrimdışı referans kullanılıyor.")
            hava = varsayilan_cevrimdisi_hava()

    sonuc = iterasyonlu_hibrit_deney_calistir(hava=hava, seed=args.seed)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(sonuc, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    print(
        f"Hava kaynağı: {hava['kaynak']} | "
        f"Sıcaklık: {hava['sicaklik_c']} °C | "
        f"Basınç: {hava['basinc_hpa']} hPa | "
        f"Rüzgâr: {hava['ruzgar_hizi_ms']} m/s @ {hava['ruzgar_yonu_derece']}° | "
        f"ρ: {hava['hava_yogunlugu_kg_m3']} kg/m³"
    )
    print("maxiter | nit  | maliyet   | uzunluk(m) | min_açıklık(m) | 3m  | rüzgârlı_süre(s) | enerji(J)")
    for row in sonuc["iterasyon_gecmisi"]:
        print(
            f"{row['maxiter']:7d} | {row['nit']:4d} | {row['maliyet']:9.2f} | "
            f"{row['uzunluk_m']:10.2f} | {row['min_aciklik_m']:14.4f} | "
            f"{'OK ' if row['kabul_3m'] else 'RET'} | {row['ruzgar_etkili_sure_s']:16.2f} | {row['ruzgar_etkili_enerji_j']:9.1f}"
        )
    print(f"Kaydedildi: {args.out}")


if __name__ == "__main__":
    main()
