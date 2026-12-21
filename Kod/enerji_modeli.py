"""Üretilen rotalar için basit bir İHA (çok rotorlu) enerji tüketimi modeli.

E = P0 * t                      (havada kalma + seyir: uçuş süresiyle orantılı)
  + m * g * toplam_tırmanış / η (irtifa kazanmak için harcanan enerji)
  + Σ Δ(½ m v²)⁺ / η            (virajda yavaşladıktan sonra tekrar hızlanma)

Hız, virajlarda yanal ivme sınırına (a_max) göre düşer:
  düzgün eğri  : v <= sqrt(a_max / κ)                 (κ: eğrilik)
  kırık köşe   : R = δ sin(φ/2) / (1 - sin(φ/2)),  v <= sqrt(a_max R)
                 (φ: iki parça arasındaki iç açı, δ: izin verilen köşe kesme payı)

Model karşılaştırma amaçlıdır. Varsayılan ayarlarda rüzgar, batarya davranışı ve
aerodinamik sürükleme yoktur; duyarlılık analizleri için opsiyonel `ruzgar_vektoru`,
`surukleme_katsayisi` ve `v_z_max` parametreleri sağlanmıştır.
"""
from dataclasses import dataclass

import numpy as np 
from scipy.interpolate import BSpline



# GÖREV: Modelin bütün varsayımları tek yerde; duyarlılık analizinde değiştirilir.
@dataclass(frozen=True)
class EnerjiParametreleri:
    kutle: float = 1.5                                  # İHA kütlesi (kg)
    g: float = 9.81                                     # Yerçekimi ivmesi (m/s²)
    p0: float = 180.0                                   # Havada kalma + seyir gücü (W)
    verim: float = 0.70                                 # Motor + pervane verimi (η)
    v_seyir: float = 10.0                               # Seyir hızı (m/s)
    a_max: float = 4.0                                  # En büyük yanal ve boyuna ivme (m/s²)
    kose_payi: float = 0.50                             # Köşede izin verilen sapma δ (m)
    ruzgar_vektoru: tuple[float, float, float] = (0.0, 0.0, 0.0)  # (wx, wy, wz) m/s
    surukleme_katsayisi: float = 0.0                    # 0.5 * rho * Cd * A eşdeğeri (kg/m)
    v_z_max: float | None = None                        # Opsiyonel maks. dikey hız (m/s)


# GÖREV: Verilen hız sınırlarına ve ivme sınırına uyan hız profilinden enerjiyi hesaplar.
def _enerji(P, v_sinir, p):
    dP = np.diff(P, axis=0)
    ds = np.linalg.norm(dP, axis=1)
    v_ust = np.minimum(v_sinir, p.v_seyir)
    if p.v_z_max is not None and len(ds) > 0:
        tz = np.abs(dP[:, 2]) / np.maximum(ds, 1e-9)
        vz_seg = p.v_z_max / np.maximum(tz, 1e-9)
        vz_pt = np.full(len(P), np.inf)
        vz_pt[:-1] = np.minimum(vz_pt[:-1], vz_seg)
        vz_pt[1:] = np.minimum(vz_pt[1:], vz_seg)
        v_ust = np.minimum(v_ust, vz_pt)

    v2 = v_ust ** 2
    v2[0] = v2[-1] = 0.0  # Kalkışta ve varışta İHA durur
    # İleri geçiş: hızlanma a_max'i aşamaz. Geri geçiş: frenleme a_max'i aşamaz.
    for i in range(len(ds)):
        v2[i + 1] = min(v2[i + 1], v2[i] + 2 * p.a_max * ds[i])
    for i in range(len(ds) - 1, -1, -1):
        v2[i] = min(v2[i], v2[i + 1] + 2 * p.a_max * ds[i])
    v = np.sqrt(v2)
    # Sabit ivmeli parçada süre = yol / ortalama hız
    v_ort = 0.5 * (v[:-1] + v[1:])
    dt = ds / np.maximum(v_ort, 1e-9)
    sure = float(np.sum(dt))
    e_sure = p.p0 * sure
    e_tirmanis = p.kutle * p.g * float(np.sum(np.clip(dP[:, 2], 0, None))) / p.verim
    e_hizlanma = 0.5 * p.kutle * float(np.sum(np.clip(np.diff(v2), 0, None))) / p.verim

    e_surukleme = 0.0
    if p.surukleme_katsayisi > 0.0 and len(ds) > 0:
        birim = dP / np.maximum(ds[:, None], 1e-9)
        v_yer = birim * v_ort[:, None]
        w = np.asarray(p.ruzgar_vektoru, dtype=float)
        v_hava = np.linalg.norm(v_yer - w[None, :], axis=1)
        e_surukleme = float(np.sum((p.surukleme_katsayisi * (v_hava ** 3) * dt) / p.verim))

    sonuc = {
        "uzunluk_m": float(np.sum(ds)),
        "sure_s": sure,
        "e_sure_J": e_sure,
        "e_tirmanis_J": e_tirmanis,
        "e_hizlanma_J": e_hizlanma,
        "enerji_J": e_sure + e_tirmanis + e_hizlanma + e_surukleme,
    }
    if p.surukleme_katsayisi > 0.0:
        sonuc["e_surukleme_J"] = e_surukleme
    return sonuc


# GÖREV: Parçalı doğrusal (PSO/GA) rotanın enerjisi. Köşelerde hız, dönüş açısına göre düşer.
def cokgen_enerjisi(waypointler, p=EnerjiParametreleri(), adim=0.05):
    W = np.asarray(waypointler, dtype=float)
    W = W[np.r_[True, np.linalg.norm(np.diff(W, axis=0), axis=1) > 1e-9]]
    noktalar, sinirlar = [W[:1]], [np.array([p.v_seyir])]
    for i in range(len(W) - 1):
        n = max(1, int(np.ceil(np.linalg.norm(W[i + 1] - W[i]) / adim)))
        t = np.linspace(0, 1, n + 1)[1:, None]
        noktalar.append(W[i] + t * (W[i + 1] - W[i]))
        s = np.full(n, p.v_seyir)
        if i + 2 < len(W):  # Bu parçanın sonu bir köşe
            a, b = W[i] - W[i + 1], W[i + 2] - W[i + 1]
            c = np.clip(a @ b / (np.linalg.norm(a) * np.linalg.norm(b)), -1, 1)
            k = np.sin(np.arccos(c) / 2)
            if 1 - k > 1e-12:
                s[-1] = np.sqrt(p.a_max * p.kose_payi * k / (1 - k))
        sinirlar.append(s)
    return _enerji(np.vstack(noktalar), np.concatenate(sinirlar), p)


# GÖREV: Hibrit (kübik B-spline) rotanın enerjisi. Hız sınırı gerçek eğrilikten gelir.
def bspline_enerjisi(Q, p=EnerjiParametreleri(), n=6000, derece=3):
    Q = np.asarray(Q, dtype=float)
    k = len(Q)
    dugum = np.r_[np.zeros(derece), np.linspace(0, 1, k - derece + 1), np.ones(derece)]
    egri = BSpline(dugum, Q, derece)
    u = np.linspace(0, 1, n)
    V, A = egri(u, 1), egri(u, 2)
    kappa = np.linalg.norm(np.cross(V, A), axis=1) / np.maximum(np.linalg.norm(V, axis=1), 1e-9) ** 3
    return _enerji(egri(u), np.sqrt(p.a_max / np.maximum(kappa, 1e-12)), p)
