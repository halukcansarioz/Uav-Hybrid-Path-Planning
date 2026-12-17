"""Gerçek arazi verisi üzerinde 3B İHA rota planlama (PSO + analitik gradyanlı L-BFGS-B).

Veri: USGS sayısal yükselti modeli, Jacksboro fayı (Tennessee, ABD), yaklaşık 90 m çözünürlük.
Matplotlib ile birlikte dağıtılır (jacksboro_fault_dem.npz), internet gerekmez.

Problem: İHA, tavan irtifasını (900 m) aşmadan ve araziye 50 m'den fazla yaklaşmadan
başlangıçtan hedefe gitmelidir. Bu yüzden yüksek sırtların üzerinden değil, vadilerden geçmek zorundadır.
Bütün koordinatlar kilometredir.
"""
import time

import matplotlib.cbook as cbook
import numpy as np
from scipy.interpolate import BSpline, RectBivariateSpline
from scipy.ndimage import gaussian_filter, map_coordinates
from scipy.optimize import minimize

# --- Gerçek yükselti verisini yükle ---
_veri = cbook.get_sample_data("jacksboro_fault_dem.npz")
YUKSEKLIK = np.flipud(_veri["elevation"].astype(float)) / 1000.0   # km; satır 0 = güney
_enlem = np.deg2rad(36.59)
DY = float(_veri["dy"]) * 111.0                  # satır aralığı (km)
DX = float(_veri["dx"]) * 111.0 * np.cos(_enlem)  # sütun aralığı (km)
NY, NX = YUKSEKLIK.shape
X_MAX, Y_MAX = (NX - 1) * DX, (NY - 1) * DY

PAY = 0.050        # Araziye izin verilen en az dikey mesafe (km)
TAVAN = 0.900      # En yüksek uçuş irtifası, deniz seviyesinden (km)
OPT_PAYI = 0.075   # Optimizasyonda hedeflenen mesafe (doğrulama payından biraz büyük)
TABAN = 0.250

# Gradyan için pürüzsüz arazi yüzeyi (türevi analitik alınabilir)
_yuzey = RectBivariateSpline(np.arange(NY) * DY, np.arange(NX) * DX, gaussian_filter(YUKSEKLIK, 1.0))


# GÖREV: Ham (yumuşatılmamış) gerçek arazinin yüksekliği. Güvenlik kontrolü bununla yapılır.
def arazi(x, y):
    return map_coordinates(YUKSEKLIK, [np.asarray(y) / DY, np.asarray(x) / DX], order=1, mode="nearest")


def _nokta(sutun, satir_ustten):
    x, y = sutun * DX, (NY - 1 - satir_ustten) * DY
    return np.array([x, y, float(arazi([x], [y])[0]) + 0.120])


BASLANGIC = _nokta(330, 285)   # Güneydoğudaki ova
HEDEF = _nokta(75, 190)        # Batıdaki dağların içinde bir vadi
ALT = np.array([0.0, 0.0, TABAN])
UST = np.array([X_MAX, Y_MAX, TAVAN])


# GÖREV: Rotayı ham arazide yoğun örnekleyip en küçük yerden yüksekliği ölçer (kabul testi).
def min_aciklik(P):
    return float(np.min(P[:, 2] - arazi(P[:, 0], P[:, 1])))


def cokgen(W, n):
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(W, axis=0), axis=1))]
    t = np.linspace(0, s[-1], n)
    return np.column_stack([np.interp(t, s, W[:, k]) for k in range(3)])


def uzunluk(P):
    return float(np.sum(np.linalg.norm(np.diff(P, axis=0), axis=1)))


# GÖREV: AŞAMA 1. PSO ile araziye çarpmayan kaba rota arar (her parçacık = bir aday rota).
def pso(seed, n_wp=10, n_parcacik=120, n_iter=250):
    rng = np.random.default_rng(seed)
    duz = np.linspace(BASLANGIC, HEDEF, n_wp + 2)[1:-1]
    x = duz[None] + rng.normal(0, 1, (n_parcacik, n_wp, 3)) * [4.0, 5.0, 0.12]
    x = np.clip(x, ALT, UST)
    v = np.zeros_like(x)

    def maliyet(X):
        W = np.concatenate([np.broadcast_to(BASLANGIC, (len(X), 1, 3)), X, np.broadcast_to(HEDEF, (len(X), 1, 3))], 1)
        t = np.linspace(0, 1, 40, endpoint=False)[None, None, :, None]
        P = (W[:, :-1, None] * (1 - t) + W[:, 1:, None] * t).reshape(len(X), -1, 3)
        ds = np.linalg.norm(np.diff(W, axis=1), axis=2)
        ihlal = np.clip(arazi(P[..., 0].ravel(), P[..., 1].ravel()).reshape(P.shape[:2]) + OPT_PAYI - P[..., 2], 0, None)
        w = np.repeat(ds / 40, 40, axis=1)
        return ds.sum(1) + 4000 * (ihlal * w).sum(1) + 200 * ihlal.max(1)

    f = maliyet(x)
    pb, pf = x.copy(), f.copy()
    for it in range(n_iter):
        g = pb[pf.argmin()]
        w = 0.9 - 0.5 * it / (n_iter - 1)
        r1, r2 = rng.random(x.shape), rng.random(x.shape)
        v = w * v + 1.5 * r1 * (pb - x) + 1.5 * r2 * (g - x)
        v = np.clip(v, [-2, -2, -0.08], [2, 2, 0.08])
        x = np.clip(x + v, ALT, UST)
        f = maliyet(x)
        iyi = f < pf
        pb[iyi], pf[iyi] = x[iyi], f[iyi]
    return np.vstack([BASLANGIC, pb[pf.argmin()], HEDEF])


def bspline_matrisi(n_ctrl, n, turev=0, derece=3):
    dugum = np.r_[np.zeros(derece), np.linspace(0, 1, n_ctrl - derece + 1), np.ones(derece)]
    return BSpline(dugum, np.eye(n_ctrl), derece)(np.linspace(0, 1, n), turev)


# GÖREV: Amaç fonksiyonu J = uzunluk + pürüzsüzlük + arazi cezası ve analitik gradyanı.
def amac_ve_gradyan(z, n_ctrl, B, D2, w_engel=4000.0, w_duz=2.0):
    Q = np.vstack([BASLANGIC, z.reshape(-1, 3), HEDEF])
    P = B @ Q
    n = len(P)
    # 1) Yol uzunluğu
    d = np.diff(P, axis=0)
    L = np.sqrt((d ** 2).sum(1) + 1e-12)
    u = d / L[:, None]
    gP = np.zeros_like(P)
    gP[1:] += u
    gP[:-1] -= u
    J = L.sum()
    # 2) Arazi cezası: (arazi + pay - irtifa)+ karesinin ortalaması; zincir kuralıyla türev
    y_, x_ = P[:, 1], P[:, 0]
    e = np.clip(_yuzey.ev(y_, x_) + OPT_PAYI - P[:, 2], 0, None)
    J += w_engel * np.mean(e ** 2) * 100
    c = w_engel * 200 * e / n
    gP[:, 0] += c * _yuzey.ev(y_, x_, dy=1)
    gP[:, 1] += c * _yuzey.ev(y_, x_, dx=1)
    gP[:, 2] -= c
    gQ = B.T @ gP
    # 3) Pürüzsüzlük: kontrol noktalarının ikinci farkları
    A = D2 @ Q
    J += w_duz * (A ** 2).sum()
    gQ += 2 * w_duz * D2.T @ A
    return J, gQ[1:-1].ravel()


# GÖREV: AŞAMA 2. Verilen başlangıç rotasını L-BFGS-B ile iyileştirir.
def lbfgs(W, n_ctrl=60, w_engel=4000.0):
    B = bspline_matrisi(n_ctrl, 600)
    D2 = np.diff(np.eye(n_ctrl), 2, axis=0)
    z0 = cokgen(W, n_ctrl)[1:-1].ravel()
    sinir = list(zip(np.tile(ALT, n_ctrl - 2), np.tile(UST, n_ctrl - 2)))
    r = minimize(amac_ve_gradyan, z0, args=(n_ctrl, B, D2, w_engel), jac=True, method="L-BFGS-B",
                 bounds=sinir, options={"maxiter": 3000, "maxcor": 20})
    return np.vstack([BASLANGIC, r.x.reshape(-1, 3), HEDEF]), int(r.nit)


def egri(Q, n=10000):
    return bspline_matrisi(len(Q), n) @ Q


def guvenli_mi(P):
    return min_aciklik(P) >= PAY and float(P[:, 2].max()) <= TAVAN + 1e-9


# GÖREV: Üç yöntemden birini çalıştırır. PSO ve hibrit, güvenli sonuç çıkmazsa en çok 4 kez dener.
def coz(yontem, seed=0, max_deneme=4):
    t0 = time.perf_counter()
    if yontem == "gradyan":
        Q, nit = lbfgs(np.vstack([BASLANGIC, HEDEF]))
        P = egri(Q)
        return {"P": P, "guvenli": guvenli_mi(P), "deneme": 1, "sure_s": time.perf_counter() - t0}
    en_iyi = None
    for k in range(max_deneme):
        W = pso(seed + 1000 * k)
        if yontem == "pso":
            P = np.vstack([cokgen(W[i:i + 2], 1200) for i in range(len(W) - 1)])
            aday = {"P": P, "W": W}
        else:
            Q, nit = lbfgs(W, w_engel=4000.0 * 3 ** k)
            aday = {"P": egri(Q), "Q": Q, "W": W, "nit": nit}
        aday.update(guvenli=guvenli_mi(aday["P"]), deneme=k + 1, aciklik=min_aciklik(aday["P"]))
        if en_iyi is None or aday["aciklik"] > en_iyi["aciklik"]:
            en_iyi = aday
        if aday["guvenli"]:
            en_iyi = aday
            break
    en_iyi["deneme"] = k + 1
    en_iyi["sure_s"] = time.perf_counter() - t0
    return en_iyi
