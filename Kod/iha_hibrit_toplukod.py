"""TOPLU KOD: UAV hibrit PSO + L-BFGS-B 3B rota planlama (tek dosya).
Icerik: 1) surekli guvenlik denetleyicisi  2) ana program.
Calistirma: python iha_hibrit_toplukod.py
"""
from __future__ import annotations

# ===== BOLUM 1: surekli_guvenlik =====


from dataclasses import dataclass
from typing import Callable, Iterable

import numpy as np
from scipy.interpolate import BSpline


@dataclass(frozen=True)
class _Interval:
    left: float
    right: float
    depth: int
    speed_bound: float


def _positive_finite(value: float, name: str) -> float:
    if isinstance(value, (bool, np.bool_)) or not np.isscalar(value):
        raise ValueError(f"{name} must be a positive finite number.")
    value = float(value)
    if not np.isfinite(value) or value <= 0.0:
        raise ValueError(f"{name} must be a positive finite number.")
    return value


def _nonnegative_finite(value: float, name: str) -> float:
    if isinstance(value, (bool, np.bool_)) or not np.isscalar(value):
        raise ValueError(f"{name} must be a nonnegative finite number.")
    value = float(value)
    if not np.isfinite(value) or value < 0.0:
        raise ValueError(f"{name} must be a nonnegative finite number.")
    return value


def _nonnegative_int(value: int, name: str, *, minimum: int = 0) -> int:
    if isinstance(value, (bool, np.bool_)) or not isinstance(value, (int, np.integer)):
        raise ValueError(f"{name} must be an integer >= {minimum}.")
    value = int(value)
    if value < minimum:
        raise ValueError(f"{name} must be an integer >= {minimum}.")
    return value


def _points_3d(points: object, name: str, minimum: int) -> np.ndarray:
    array = np.asarray(points, dtype=float)
    if array.ndim != 2 or array.shape[1] != 3 or len(array) < minimum:
        raise ValueError(f"{name} must have shape (N, 3), N >= {minimum}.")
    if not np.all(np.isfinite(array)):
        raise ValueError(f"{name} must contain only finite coordinates.")
    return array


def _obstacle_array(obstacles: Iterable[Iterable[float]]) -> np.ndarray:
    rows = list(obstacles)
    if not rows:
        return np.empty((0, 4), dtype=float)
    array = np.asarray(rows, dtype=float)
    if array.ndim != 2 or array.shape[1] != 4:
        raise ValueError("Each cylinder must be (center_x, center_y, radius, height).")
    if not np.all(np.isfinite(array)):
        raise ValueError("Obstacle parameters must be finite.")
    if np.any(array[:, 2] <= 0.0) or np.any(array[:, 3] <= 0.0):
        raise ValueError("Cylinder radius and height must be positive.")
    return array


def _minimum_cylinder_clearance(point: np.ndarray, obstacles: np.ndarray) -> float:
    """Exact signed distance to the union of vertical cylinders (base z=0)."""
    if len(obstacles) == 0:
        return float("inf")
    dx = point[0] - obstacles[:, 0]
    dy = point[1] - obstacles[:, 1]
    radial = np.hypot(dx, dy)
    q_radial = radial - obstacles[:, 2]
    q_vertical = np.abs(point[2] - obstacles[:, 3] / 2.0) - obstacles[:, 3] / 2.0

    # Standard signed-distance formula for a finite cylinder:
    # norm(max(q, 0)) + min(max(qx, qz), 0).
    outside = np.hypot(np.maximum(q_radial, 0.0), np.maximum(q_vertical, 0.0))
    inside = np.minimum(np.maximum(q_radial, q_vertical), 0.0)
    signed = outside + inside
    return float(np.min(signed))


def _certify(
    evaluator: Callable[[float], np.ndarray],
    intervals: list[_Interval],
    obstacles: np.ndarray,
    safety_margin_m: float,
    uncertainty_margin_m: float,
    max_depth: int,
    max_intervals: int,
) -> dict[str, object]:
    if len(obstacles) == 0:
        return {
            "certified": True,
            "safe": True,
            "uncertainty_margin_m": float(uncertainty_margin_m),
            "status": "no_obstacles",
            "certified_min_clearance_m": float("inf"),
            "min_sampled_clearance_m": float("inf"),
            "uncertainty_adjusted_min_sampled_clearance_m": float("inf"),
            "evaluated_points": 0,
            "evaluated_intervals": 0,
            "unresolved_intervals": 0,
            "max_depth_reached": 0,
        }

    stack = list(intervals)
    certified_lower_bounds: list[float] = []
    min_sampled = float("inf")
    evaluated_points = 0
    evaluated_intervals = 0
    unresolved = 0
    deepest = 0

    while stack:
        if evaluated_intervals >= max_intervals:
            unresolved += len(stack)
            return {
                "certified": False,
                "safe": False,
                "uncertainty_margin_m": float(uncertainty_margin_m),
                "status": "uncertain_not_certified",
                "certified_min_clearance_m": None,
                "min_sampled_clearance_m": float(min_sampled),
                "uncertainty_adjusted_min_sampled_clearance_m": float(min_sampled - uncertainty_margin_m),
                "evaluated_points": evaluated_points,
                "evaluated_intervals": evaluated_intervals,
                "unresolved_intervals": unresolved,
                "max_depth_reached": deepest,
            }

        item = stack.pop()
        evaluated_intervals += 1
        deepest = max(deepest, item.depth)
        midpoint = (item.left + item.right) * 0.5
        point = np.asarray(evaluator(midpoint), dtype=float).reshape(3)
        if not np.all(np.isfinite(point)):
            return {
                "certified": False,
                "safe": False,
                "uncertainty_margin_m": float(uncertainty_margin_m),
                "status": "invalid_curve_evaluation",
                "certified_min_clearance_m": None,
                "min_sampled_clearance_m": float(min_sampled),
                "uncertainty_adjusted_min_sampled_clearance_m": float(min_sampled - uncertainty_margin_m),
                "evaluated_points": evaluated_points,
                "evaluated_intervals": evaluated_intervals,
                "unresolved_intervals": unresolved + len(stack) + 1,
                "max_depth_reached": deepest,
            }
        distance = _minimum_cylinder_clearance(point, obstacles)
        evaluated_points += 1
        min_sampled = min(min_sampled, distance)

        half_width = (item.right - item.left) * 0.5
        movement_bound = item.speed_bound * half_width
        # Small downward guard makes floating-point rounding conservative.
        robust_distance = distance - uncertainty_margin_m
        rounding_guard = 1e-10 * max(
            1.0, abs(distance), abs(robust_distance), movement_bound
        )
        clearance_lower_bound = robust_distance - movement_bound - rounding_guard

        if robust_distance < safety_margin_m:
            return {
                "certified": False,
                "safe": False,
                "uncertainty_margin_m": float(uncertainty_margin_m),
                "status": "collision_or_margin_violation",
                "certified_min_clearance_m": None,
                "min_sampled_clearance_m": float(min_sampled),
                "uncertainty_adjusted_min_sampled_clearance_m": float(min_sampled - uncertainty_margin_m),
                "evaluated_points": evaluated_points,
                "evaluated_intervals": evaluated_intervals,
                "unresolved_intervals": unresolved + len(stack),
                "max_depth_reached": deepest,
            }

        if clearance_lower_bound >= safety_margin_m:
            certified_lower_bounds.append(clearance_lower_bound)
            continue

        if item.depth >= max_depth:
            unresolved += 1
            return {
                "certified": False,
                "safe": False,
                "uncertainty_margin_m": float(uncertainty_margin_m),
                "status": "uncertain_not_certified",
                "certified_min_clearance_m": None,
                "min_sampled_clearance_m": float(min_sampled),
                "uncertainty_adjusted_min_sampled_clearance_m": float(min_sampled - uncertainty_margin_m),
                "evaluated_points": evaluated_points,
                "evaluated_intervals": evaluated_intervals,
                "unresolved_intervals": unresolved + len(stack),
                "max_depth_reached": deepest,
            }

        midpoint = (item.left + item.right) * 0.5
        stack.append(_Interval(midpoint, item.right, item.depth + 1, item.speed_bound))
        stack.append(_Interval(item.left, midpoint, item.depth + 1, item.speed_bound))

    return {
        "certified": True,
        "safe": True,
        "uncertainty_margin_m": float(uncertainty_margin_m),
        "status": "safe_certified",
        "certified_min_clearance_m": float(min(certified_lower_bounds)),
        "min_sampled_clearance_m": float(min_sampled),
        "uncertainty_adjusted_min_sampled_clearance_m": float(min_sampled - uncertainty_margin_m),
        "evaluated_points": evaluated_points,
        "evaluated_intervals": evaluated_intervals,
        "unresolved_intervals": 0,
        "max_depth_reached": deepest,
    }


def check_bspline_continuous_safety(
    control_points: object,
    obstacles: Iterable[Iterable[float]],
    safety_margin_m: float = 3.0,
    *,
    uncertainty_margin_m: float = 0.0,
    degree: int = 3,
    max_depth: int = 20,
    max_intervals: int = 100_000,
) -> dict[str, object]:
    """Certify clearance over the full clamped-uniform B-spline, not just samples.

    The derivative of a B-spline is another B-spline. On each non-zero knot span
    its derivative lies in the convex hull of the active derivative control points;
    the largest norm among those points is therefore a valid speed upper bound.
    """
    points = _points_3d(control_points, "control_points", minimum=2)
    if isinstance(degree, (bool, np.bool_)) or not isinstance(degree, (int, np.integer)):
        raise ValueError("degree must be an integer.")
    degree = int(degree)
    if degree < 1 or degree >= len(points):
        raise ValueError("degree must satisfy 1 <= degree < number of control points.")
    margin = _positive_finite(safety_margin_m, "safety_margin_m")
    uncertainty = _nonnegative_finite(uncertainty_margin_m, "uncertainty_margin_m")
    depth = _nonnegative_int(max_depth, "max_depth")
    budget = _nonnegative_int(max_intervals, "max_intervals", minimum=1)
    obstacle_array = _obstacle_array(obstacles)

    n_ctrl = len(points)
    n_internal = n_ctrl - degree - 1
    internal = (
        np.linspace(0.0, 1.0, n_internal + 2)[1:-1]
        if n_internal > 0
        else np.empty(0, dtype=float)
    )
    knots = np.concatenate(
        (np.zeros(degree + 1), internal, np.ones(degree + 1))
    )
    spline = BSpline(knots, points, degree, extrapolate=False)

    denominator = knots[degree + 1 : degree + 1 + n_ctrl - 1] - knots[1:n_ctrl]
    differences = np.diff(points, axis=0)
    derivative_control = np.zeros_like(differences)
    valid = denominator > 0.0
    derivative_control[valid] = (
        degree * differences[valid] / denominator[valid, None]
    )

    # Split at every distinct knot so a single active derivative control hull
    # provides a valid speed bound for each initial interval.
    unique_knots = np.unique(knots)
    intervals: list[_Interval] = []
    for left, right in zip(unique_knots[:-1], unique_knots[1:]):
        if right - left <= 1e-14:
            continue
        midpoint = (left + right) * 0.5
        span = int(np.searchsorted(knots, midpoint, side="right") - 1)
        span = min(max(span, degree), n_ctrl - 1)
        active = derivative_control[span - degree : span]
        speed_bound = float(np.max(np.linalg.norm(active, axis=1))) if len(active) else 0.0
        intervals.append(_Interval(float(left), float(right), 0, speed_bound))

    return _certify(
        lambda parameter: spline(parameter),
        intervals,
        obstacle_array,
        margin,
        uncertainty,
        depth,
        budget,
    )


def check_polyline_continuous_safety(
    points: object,
    obstacles: Iterable[Iterable[float]],
    safety_margin_m: float = 3.0,
    *,
    uncertainty_margin_m: float = 0.0,
    max_depth: int = 20,
    max_intervals: int = 100_000,
) -> dict[str, object]:
    """Certify clearance over every straight segment of a 3D polyline."""
    path = _points_3d(points, "points", minimum=2)
    margin = _positive_finite(safety_margin_m, "safety_margin_m")
    uncertainty = _nonnegative_finite(uncertainty_margin_m, "uncertainty_margin_m")
    depth = _nonnegative_int(max_depth, "max_depth")
    budget = _nonnegative_int(max_intervals, "max_intervals", minimum=1)
    obstacle_array = _obstacle_array(obstacles)

    intervals: list[_Interval] = []
    evaluators: list[Callable[[float], np.ndarray]] = []
    for start, end in zip(path[:-1], path[1:]):
        delta = end - start
        speed_bound = float(np.linalg.norm(delta))
        evaluators.append(lambda value, p=start.copy(), d=delta.copy(): p + value * d)
        intervals.append(_Interval(0.0, 1.0, 0, speed_bound))

    if len(obstacle_array) == 0:
        return _certify(
            lambda _: path[0], [], obstacle_array, margin, uncertainty, depth, budget
        )

    # Reuse the common interval certifier while preserving independent segment
    # parameters by remapping the stack's normalized interval to its segment.
    # A single global evaluator cannot infer segment identity, so certify each
    # segment independently and combine the conservative results.
    results = []
    for evaluator, interval in zip(evaluators, intervals):
        result = _certify(
            evaluator, [interval], obstacle_array, margin, uncertainty, depth, budget
        )
        results.append(result)
        if not result["safe"]:
            break

    evaluated_points = sum(int(item["evaluated_points"]) for item in results)
    evaluated_intervals = sum(int(item["evaluated_intervals"]) for item in results)
    unresolved = sum(int(item["unresolved_intervals"]) for item in results)
    min_sampled = min(float(item["min_sampled_clearance_m"]) for item in results)
    deepest = max(int(item["max_depth_reached"]) for item in results)
    safe = len(results) == len(intervals) and all(bool(item["safe"]) for item in results)
    certified_bounds = [
        float(item["certified_min_clearance_m"])
        for item in results
        if item["certified_min_clearance_m"] is not None
    ]
    return {
        "certified": safe,
        "safe": safe,
        "uncertainty_margin_m": float(uncertainty_margin_m),
        "status": "safe_certified" if safe else str(results[-1]["status"]),
        "certified_min_clearance_m": min(certified_bounds) if safe else None,
        "min_sampled_clearance_m": min_sampled,
        "uncertainty_adjusted_min_sampled_clearance_m": min_sampled - uncertainty_margin_m,
        "evaluated_points": evaluated_points,
        "evaluated_intervals": evaluated_intervals,
        "unresolved_intervals": unresolved,
        "max_depth_reached": deepest,
    }


# ===== BOLUM 2: ana program =====
"""
İnsansız Hava Araçlarında (İHA) Meta-Sezgisel (PSO / GA) ve Analitik Gradyan Tabanlı
(L-BFGS-B, Armijo GD, Nesterov, Adam) Hibrit 3 Boyutlu Rota Planlama Uygulaması

- Aşama 1 (Küresel Arama): PSO veya Genetik Algoritma (GA)
- Aşama 2 (Yerel Pürüzsüzleştirme): Kapalı form analitik gradyan + standart SciPy
  L-BFGS-B, Armijo GD, Nesterov (NAG) veya Adam + Kübik B-Spline

Gereksinimler: numpy, scipy (B-spline ve standart L-BFGS-B çözücüsü için), matplotlib
Çalıştırma: python3 iha_hibrit_rota_planlama.py
"""

# GÖREV: Bu dosya projenin ana kodudur. Akış sırası:
#   1) Uçuş sahası ve engeller tanımlanır
#   2) Aşama 1: PSO (veya GA) kaba bir rota bulur
#   3) Aşama 2: L-BFGS-B bu rotayı B-spline eğrisi olarak yumuşatır
#   4) Güvenlik kapısı rotanın engellere en az 3 m uzak olduğunu denetler
#   5) Metrikler hesaplanır, tablolar ve grafikler üretilir
# --- Kütüphaneler ---
from functools import lru_cache
import json
import os
import time
import numpy as np
from scipy.interpolate import BSpline
from scipy.optimize import minimize
import matplotlib
if not os.environ.get("MPLBACKEND"):
    matplotlib.use("Agg")
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d import Axes3D  # noqa: F401

_DEFAULT_SEED = 42  # Tekrarlanabilirlik için varsayılan tohum

# 1. UÇUŞ SAHASI VE ENGEL TANIMLARI (100m x 100m x 50m)
# İHA'nın kalktığı nokta (x, y, z) metre
BASLANGIC = np.array([5.0, 5.0, 8.0])
# İHA'nın varacağı nokta (x, y, z) metre
HEDEF = np.array([95.0, 95.0, 32.0])

# 3B Silindirik Engeller: (merkez_x, merkez_y, yarıçap, yükseklik)
# Sahadaki 8 engel. Her biri yerden yükselen dik bir silindirdir.
ENGELLER = [
    (25.0, 25.0, 10.0, 42.0),
    (45.0, 20.0, 8.5, 38.0),
    (38.0, 52.0, 11.0, 45.0),
    (58.0, 56.0, 10.5, 48.0),
    (75.0, 40.0, 9.0, 36.0),
    (22.0, 72.0, 9.5, 40.0),
    (72.0, 76.0, 10.0, 46.0),
    (50.0, 82.0, 8.0, 35.0),
]

GUVENLIK_PAYI = 3.0  # Engellere minimum güvenli yaklaşma mesafesi (m)
Z_MIN, Z_MAX = 3.0, 48.0  # İrtifa sınırları (m)


# GÖREV: "Bu noktalar en yakın engele kaç metre uzakta?" sorusunu cevaplar (gradyan istemeyenler için).
def engel_mesafesi_3b(noktalar: np.ndarray) -> np.ndarray:
    """Her bir 3B noktanın en yakın engele olan işaretli mesafesini hesaplar."""
    d_min, _ = engel_mesafesi_ve_gradyani_3b(noktalar)
    return d_min


# GÖREV: Her nokta için (1) en yakın engele uzaklığı, (2) bu uzaklığın hangi yönde en hızlı arttığını
# (gradyan) hesaplar. Uzaklık negatifse nokta engelin içindedir.
def engel_mesafesi_ve_gradyani_3b(noktalar: np.ndarray):
    """Her 3B nokta için en yakın engele olan işaretli mesafe d(p) ve gradyanı ∇_p d(p)."""
    noktalar = np.asarray(noktalar, dtype=float)
    if noktalar.ndim != 2 or noktalar.shape[1] != 3:
        raise ValueError("noktalar (N, 3) biçiminde bir dizi olmalıdır.")
    n_nokta = len(noktalar)
    if not ENGELLER:
        return np.full(n_nokta, np.inf), np.zeros((n_nokta, 3))
    min_aciklik = np.full(n_nokta, np.inf)
    grad_d = np.zeros((n_nokta, 3))

    # Her engeli sırayla dene, en yakın olanı sakla
    for cx, cy, r, h in ENGELLER:
        dx = noktalar[:, 0] - cx
        dy = noktalar[:, 1] - cy
        r_xy = np.sqrt(dx ** 2 + dy ** 2 + 1e-12)
        # Yatayda silindir duvarına uzaklık: merkeze uzaklık eksi yarıçap
        d_xy = r_xy - r
        # Nokta silindirin tepesinden yüksekte mi?
        ustunde = noktalar[:, 2] > h
        d_z = noktalar[:, 2] - h

        d_xy_pos = np.maximum(d_xy, 0.0)
        d_top = np.sqrt(d_xy_pos ** 2 + d_z ** 2 + 1e-12)
        # Tepeden yüksekse üst kenara olan uzaklık, değilse duvara olan uzaklık kullanılır
        d_engel = np.where(ustunde, d_top, d_xy)

        g_k = np.zeros((n_nokta, 3))
        ux, uy = dx / r_xy, dy / r_xy

        # Yandaki noktalar için gradyan: merkezden dışarı doğru
        mask_yan = ~ustunde
        g_k[mask_yan, 0] = ux[mask_yan]
        g_k[mask_yan, 1] = uy[mask_yan]

        # Üstteki noktalar için gradyan: hem dışarı hem yukarı
        mask_ust = ustunde
        olcek_xy = np.where(d_xy > 0.0, d_xy_pos / d_top, 0.0)
        g_k[mask_ust, 0] = olcek_xy[mask_ust] * ux[mask_ust]
        g_k[mask_ust, 1] = olcek_xy[mask_ust] * uy[mask_ust]
        g_k[mask_ust, 2] = d_z[mask_ust] / d_top[mask_ust]

        # Bu engel öncekilerden yakınsa sonucu güncelle
        daha_yakin = d_engel < min_aciklik
        min_aciklik = np.where(daha_yakin, d_engel, min_aciklik)
        grad_d[daha_yakin] = g_k[daha_yakin]

    return min_aciklik, grad_d


# GÖREV: Köşeli rotanın üzerine eşit aralıklarla n_ornek adet nokta dizer.
def cokgen_ornekle(yol_noktalari: np.ndarray, n_ornek: int = 150) -> np.ndarray:
    """Parçalı doğrusal rotayı yay uzunluğu boyunca eşit aralıklarla örnekler."""
    # Ardışık köşeler arasındaki parçalar ve uzunlukları
    farklar = np.diff(yol_noktalari, axis=0)
    uzunluklar = np.linalg.norm(farklar, axis=1)
    kumulatif = np.concatenate([[0.0], np.cumsum(uzunluklar)])
    toplam = kumulatif[-1] if kumulatif[-1] > 1e-9 else 1.0
    # Toplam uzunluğu eşit parçalara böl
    s_eval = np.linspace(0.0, toplam, n_ornek)
    noktalar = np.zeros((n_ornek, 3))
    # x, y ve z için ayrı ayrı doğrusal ara değer hesapla
    for dim in range(3):
        noktalar[:, dim] = np.interp(s_eval, kumulatif, yol_noktalari[:, dim])
    return noktalar


# =====================================================================
# AŞAMA 1: KÜRESEL TASLAK ARAMA (PSO VE ALTERNATİF GENETİK ALGORİTMA)
# =====================================================================
# GÖREV: PSO ve GA için "bu aday rota ne kadar kötü?" puanını hesaplar. Küçük olan daha iyidir.
# Puan = uzunluk + engele yaklaşma cezası + keskin dönüş cezası
def taslak_maliyet(duz_vektor: np.ndarray, n_wp: int = 6, guvenlik_hedefi: float = GUVENLIK_PAYI) -> float:
    """Aday taslak rotanın (PSO/GA) uzunluk + engel çarpışma + dönüş cezası maliyetini vektörel hesaplar."""
    # 18 sayılık vektörü 6 adet (x, y, z) noktasına çevir, başa ve sona kalkış/hedefi ekle
    ara_noktalar = duz_vektor.reshape(n_wp, 3)
    yol = np.vstack([BASLANGIC, ara_noktalar, HEDEF])
    farklar = np.diff(yol, axis=0)
    normlar = np.linalg.norm(farklar, axis=1)
    uzunluk = np.sum(normlar)

    # Rota üzerinde 160 noktada engel uzaklığını ölç
    ornekliler = cokgen_ornekle(yol, n_ornek=160)
    aciklik = engel_mesafesi_3b(ornekliler)
    # Güvenlik hedefinden ne kadar içeri girilmiş? (girilmemişse 0)
    ihlal = np.maximum(0.0, guvenlik_hedefi - aciklik)
    engel_cezasi = np.sum(ihlal ** 2) * 280.0 + np.sum(aciklik < guvenlik_hedefi) * 22.0

    # Ardışık iki parça arasındaki açının kosinüsü: 1 = düz, küçüldükçe keskin dönüş
    payda = normlar[:-1] * normlar[1:]
    gecerli = payda > 1e-12
    ic_carpim = np.einsum("ij,ij->i", farklar[:-1], farklar[1:])
    cos_a = np.ones_like(payda)
    cos_a[gecerli] = np.clip(ic_carpim[gecerli] / payda[gecerli], -1.0, 1.0)
    donus_cezasi = np.sum((1.0 - cos_a[gecerli]) * 10.0)

    # Üç bileşenin toplamı rotanın maliyetidir
    return float(uzunluk + engel_cezasi + donus_cezasi)


# PSO ve GA aynı maliyet fonksiyonunu kullanır
pso_maliyet = taslak_maliyet


# GÖREV: Aşama 1. Parçacık Sürü Optimizasyonu ile engellerden kaçan kaba rotayı bulur.
# Döndürür: (en iyi rota, iterasyonlara göre en iyi maliyet, geçen süre)
def pso_calistir(n_wp: int = 6, n_parcacik: int = 60, n_iter: int = 120, guvenlik_hedefi: float = GUVENLIK_PAYI):
    """Engellerden kaçınan küresel taslak rota için Parçacık Sürü Optimizasyonu."""
    t0 = time.perf_counter()
    dim = n_wp * 3
    # Koordinatların çıkamayacağı alt ve üst sınırlar
    alt_sinir = np.tile([4.0, 4.0, Z_MIN], n_wp)
    ust_sinir = np.tile([96.0, 96.0, Z_MAX], n_wp)

    # Parçacıkları, kalkış-hedef düz çizgisinin çevresine rastgele dağıt
    duz_hat = np.linspace(BASLANGIC, HEDEF, n_wp + 2)[1:-1].flatten()
    X = np.zeros((n_parcacik, dim))
    for i in range(n_parcacik):
        sapma = np.random.normal(0.0, 20.0, size=dim)
        X[i] = np.clip(duz_hat + sapma, alt_sinir, ust_sinir)

    # Başlangıç hızları rastgele. P_en_iyi: her parçacığın kendi rekoru
    V = np.random.uniform(-4.0, 4.0, size=(n_parcacik, dim))
    P_en_iyi = X.copy()
    P_maliyet = np.array([pso_maliyet(x, n_wp, guvenlik_hedefi=guvenlik_hedefi) for x in X])

    # G_en_iyi: tüm sürünün rekoru
    g_indeks = int(np.argmin(P_maliyet))
    G_en_iyi = P_en_iyi[g_indeks].copy()
    G_maliyet = float(P_maliyet[g_indeks])
    gecmis = [G_maliyet]

    # c1: kendi rekoruna çekim gücü, c2: sürünün rekoruna çekim gücü
    c1, c2 = 1.7, 1.7
    # --- İTERASYON DÖNGÜSÜ: aşağıdaki adımlar n_iter kez tekrarlanır ---
    for it in range(n_iter):
        # Atalet: başta 0.9 (geniş arama), sonda 0.4 (ince arama)
        w = 0.9 - 0.5 * (it / max(1, n_iter - 1))
        # Her turda yeni rastgele katsayılar
        r1 = np.random.rand(n_parcacik, dim)
        r2 = np.random.rand(n_parcacik, dim)
        # 1. adım: yeni hız = atalet + kendi rekoruna çekim + sürünün rekoruna çekim
        V = w * V + c1 * r1 * (P_en_iyi - X) + c2 * r2 * (G_en_iyi - X)
        # Hız çok büyümesin diye sınırla
        V = np.clip(V, -8.0, 8.0)
        # 2. adım: yeni konum = eski konum + hız (saha dışına çıkmadan)
        X = np.clip(X + V, alt_sinir, ust_sinir)

        # 3. adım: yeni rotaların maliyetini ölç
        maliyetler = np.array([pso_maliyet(x, n_wp, guvenlik_hedefi=guvenlik_hedefi) for x in X])
        # 4. adım: kendi rekorunu kıran parçacıkların rekorunu güncelle
        iyilesen = maliyetler < P_maliyet
        P_en_iyi[iyilesen] = X[iyilesen]
        P_maliyet[iyilesen] = maliyetler[iyilesen]

        # 5. adım: sürünün rekoru kırıldıysa onu da güncelle
        en_iyi_aday = int(np.argmin(P_maliyet))
        if P_maliyet[en_iyi_aday] < G_maliyet:
            G_maliyet = float(P_maliyet[en_iyi_aday])
            G_en_iyi = P_en_iyi[en_iyi_aday].copy()
        # Yakınsama grafiği için bu turun en iyi maliyetini kaydet
        gecmis.append(G_maliyet)

    sure = time.perf_counter() - t0
    taslak_yol = np.vstack([BASLANGIC, G_en_iyi.reshape(n_wp, 3), HEDEF])
    return taslak_yol, gecmis, sure


# GÖREV: Aşama 1'in alternatifi. Aynı işi Genetik Algoritma ile yapar (PSO ile kıyaslamak için).
def ga_calistir(n_wp: int = 6, n_birey: int = 60, n_nesil: int = 120):
    """Alternatif Aşama-1 küresel arama: Gerçek kodlu Genetik Algoritma (GA)."""
    t0 = time.perf_counter()
    dim = n_wp * 3
    alt_sinir = np.tile([4.0, 4.0, Z_MIN], n_wp)
    ust_sinir = np.tile([96.0, 96.0, Z_MAX], n_wp)

    duz_hat = np.linspace(BASLANGIC, HEDEF, n_wp + 2)[1:-1].flatten()
    # Başlangıç popülasyonu: düz çizginin çevresinde rastgele rotalar
    pop = np.array([
        np.clip(duz_hat + np.random.normal(0.0, 20.0, size=dim), alt_sinir, ust_sinir)
        for _ in range(n_birey)
    ])
    maliyetler = np.array([pso_maliyet(x, n_wp) for x in pop])
    en_iyi_idx = int(np.argmin(maliyetler))
    en_iyi = pop[en_iyi_idx].copy()
    en_iyi_mal = float(maliyetler[en_iyi_idx])
    gecmis = [en_iyi_mal]

    # En iyi 4 rota her nesilde hiç değişmeden korunur
    elit = 4
    # --- NESİL DÖNGÜSÜ: seçim, çaprazlama, mutasyon ---
    for gen in range(n_nesil):
        sirali = np.argsort(maliyetler)
        yeni_pop = [pop[i].copy() for i in sirali[:elit]]
        # Mutasyonun şiddeti nesiller ilerledikçe azalır
        mut_std = 6.0 * (1.0 - 0.7 * (gen / max(1, n_nesil - 1)))

        while len(yeni_pop) < n_birey:
            # Turnuva seçimi (k=3)
            # Seçim: rastgele 3 rota al, içlerinden en iyisi ebeveyn olsun (iki kez)
            t1 = np.random.choice(n_birey, 3, replace=False)
            t2 = np.random.choice(n_birey, 3, replace=False)
            p1 = pop[t1[int(np.argmin(maliyetler[t1]))]]
            p2 = pop[t2[int(np.argmin(maliyetler[t2]))]]

            # Aritmetik çaprazlama + Gauss mutasyonu
            # Çaprazlama: iki ebeveyni rastgele oranda karıştır
            alfa = np.random.rand(dim)
            cocuk = alfa * p1 + (1.0 - alfa) * p2
            # Mutasyon: koordinatların %25'ine küçük rastgele değişiklik ekle
            mask = np.random.rand(dim) < 0.25
            cocuk[mask] += np.random.normal(0.0, mut_std, size=np.sum(mask))
            yeni_pop.append(np.clip(cocuk, alt_sinir, ust_sinir))

        # Yeni nesli değerlendir, rekor kırıldıysa sakla
        pop = np.array(yeni_pop)
        maliyetler = np.array([pso_maliyet(x, n_wp) for x in pop])
        idx = int(np.argmin(maliyetler))
        if maliyetler[idx] < en_iyi_mal:
            en_iyi_mal = float(maliyetler[idx])
            en_iyi = pop[idx].copy()
        gecmis.append(en_iyi_mal)

    sure = time.perf_counter() - t0
    taslak_yol = np.vstack([BASLANGIC, en_iyi.reshape(n_wp, 3), HEDEF])
    return taslak_yol, gecmis, sure


# =====================================================================
# AŞAMA 2: ANALİTİK GRADYAN VE SIFIRDAN GRADYAN OPTİMİZASYON ÇÖZÜCÜLERİ
# =====================================================================
# GÖREV: Kontrol noktalarından eğriyi üreten matrisleri kurar.
# B @ Q = konum, d1B @ Q = dP/du, d2B @ Q = d²P/du², d3B @ Q = d³P/du³
def bspline_matrisleri_olustur(n_ctrl: int, derece: int = 3, n_ornek: int = 150):
    """Kenetli kübik B-spline için normalize u parametresine göre türev matrislerini kurar."""
    # Düğüm vektörü: uçlarda tekrarlı olduğu için eğri tam kalkışta başlar, tam hedefte biter
    n_ic = n_ctrl - derece - 1
    dugumler = np.concatenate([
        np.zeros(derece + 1),
        np.linspace(0.0, 1.0, n_ic + 2)[1:-1] if n_ic > 0 else np.array([]),
        np.ones(derece + 1),
    ])
    u = np.linspace(0.0, 1.0, n_ornek)
    B = np.zeros((n_ornek, n_ctrl))
    d1B = np.zeros((n_ornek, n_ctrl))
    d2B = np.zeros((n_ornek, n_ctrl))
    d3B = np.zeros((n_ornek, n_ctrl))

    # Her kontrol noktasının eğriye katkısını (baz fonksiyonunu) ayrı ayrı hesapla
    for j in range(n_ctrl):
        c = np.zeros(n_ctrl)
        c[j] = 1.0
        sp = BSpline(dugumler, c, derece)
        B[:, j] = sp(u)
        d1B[:, j] = sp.derivative(1)(u)
        d2B[:, j] = sp.derivative(2)(u)
        d3B[:, j] = sp.derivative(3)(u)
    return B, d1B, d2B, d3B


# GÖREV: Aşama 2'nin kalbi. Verilen kontrol noktaları için maliyet J'yi ve gradyanını döndürür.
# J = uzunluk + pürüzsüzlük + engel cezası + eğrilik cezası
def amac_ve_analitik_gradyan(
    x: np.ndarray,
    B: np.ndarray,
    d1B: np.ndarray,
    d2B: np.ndarray,
    d3B: np.ndarray,
    engel_agirlik: float = 28.0,
    ruzgar=None,
    ucus_hizi: float = 10.0,
    ruzgar_kesme: float = 0.0,
    ruzgar_z_ref: float = 10.0,
):
    """4 bileşenli amaç fonksiyonu J(Q) ve kapalı form analitik gradyanı ∇_Q J(Q) hesaplar.

    ruzgar=None (varsayılan): uzunluk terimi Σ‖Δp‖ (rüzgârsız, tüm önceki sonuçlar bu kipte).
    ruzgar=[wx, wy, wz] (m/s, sabit rüzgâr vektörü): uzunluk terimi yerine rüzgârlı uçuş süresi
    V_hava · Σ t_i kullanılır (ruzgar_kesme=α>0 ise rüzgâr yükseklikle (z/z_ref)^α büyür).
    q = W·Δp, K = (V_hava−|W|)(V_hava+|W|), S = sqrt(q² + K·|Δp|²);
    t_i = |Δp|²/(S+q) (q>=0) veya (S−q)/K (q<0) seçilerek sayısal iptal azaltılır.
    Rüzgâr yokken bu terim Σ‖Δp‖'ye eşittir."""
    n_ctrl = B.shape[1]
    n_ornek = B.shape[0]
    # Kalkış ve hedef sabittir; yalnızca aradaki noktalar (x) optimize edilir
    Q = np.vstack([BASLANGIC, x.reshape(n_ctrl - 2, 3), HEDEF])

    # Eğri üzerindeki konum (P) ve normalize u parametresine göre türevler (V, A, J); fiziksel zaman türevleri değildir.
    P = B @ Q
    V = d1B @ Q
    A = d2B @ Q
    J = d3B @ Q

    # (1) UZUNLUK terimi ve gradyanı
    dP = np.diff(P, axis=0)
    seg_len = np.sqrt(np.sum(dP ** 2, axis=1) + 1e-12)
    uzunluk = np.sum(seg_len)
    g_seg = dP / seg_len[:, None]
    G_P_len = np.zeros_like(P)
    G_P_len[:-1] -= g_seg
    G_P_len[1:] += g_seg
    if ruzgar is not None:
        # RÜZGÂRLI SÜRE: t_i = (sqrt(q² + K·ds²) − q)/K ; maliyet = V_hava · Σ t_i  [m cinsinden]
        # Rüzgâr yüksekliğe göre değişebilir: W_i = w · (z_orta,i / z_ref)^α  (α = 0: sabit rüzgâr)
        w0 = np.asarray(ruzgar, dtype=float)
        if w0.shape != (3,) or not np.all(np.isfinite(w0)):
            raise ValueError("Rüzgâr [wx, wy, wz] biçiminde üç sonlu bileşen içermelidir.")
        try:
            v_air = float(ucus_hizi)
            shear = float(ruzgar_kesme)
            z_ref = float(ruzgar_z_ref)
        except (TypeError, ValueError, OverflowError) as exc:
            raise ValueError("Hava hızı, rüzgâr kesmesi ve referans yüksekliği sayısal olmalıdır.") from exc
        if (isinstance(ucus_hizi, (bool, np.bool_)) or not np.isfinite(v_air) or v_air <= 0.0
                or isinstance(ruzgar_kesme, (bool, np.bool_)) or not np.isfinite(shear)
                or isinstance(ruzgar_z_ref, (bool, np.bool_)) or not np.isfinite(z_ref) or z_ref <= 0.0):
            raise ValueError("Hava hızı ve referans yüksekliği pozitif/sonlu; kesme üssü sonlu olmalıdır.")
        zm = np.maximum(0.5 * (P[:-1, 2] + P[1:, 2]), 1.0)
        with np.errstate(over="ignore", invalid="ignore", divide="ignore"):
            f_z = (zm / z_ref) ** shear
            W = w0[None, :] * f_z[:, None]
        if not np.all(np.isfinite(W)):
            raise ValueError("Rüzgâr profili sonlu değerler üretmelidir.")
        wind_speed = np.linalg.norm(W, axis=1)
        # (Va-|W|)(Va+|W|), Va²-|W|² ifadesinin yakın hızlarda
        # daha az iptal hatası üreten eşdeğeridir.
        K = (v_air - wind_speed) * (v_air + wind_speed)
        if not np.all(np.isfinite(K)) or np.any(K <= 0.0):
            raise ValueError("Her örnekte rüzgâr hızı hava hızından küçük olmalıdır (V_hava² − |W|² > 0).")
        q = np.sum(dP * W, axis=1)
        ds2 = np.sum(dP ** 2, axis=1) + 1e-12
        S = np.sqrt(q ** 2 + K * ds2)
        # İşaretli q = W·Δp yönü seçer: q>=0 için ds²/(S+q),
        # q<0 için (S-q)/K daha kararlı; böylece hem kuyruk hem karşı
        # rüzgârında birbirine yakın sayıların çıkarılmasından kaçınılır.
        t_seg = np.zeros_like(ds2)
        tailwind = q >= 0.0
        tailwind_denominator = S + q
        np.divide(
            ds2, tailwind_denominator, out=t_seg,
            where=tailwind & (tailwind_denominator > 0.0),
        )
        headwind = ~tailwind
        t_seg[headwind] = (S[headwind] - q[headwind]) / K[headwind]
        uzunluk = v_air * float(np.sum(t_seg))
        # Kapalı form türevler, g = Δp − W·t ara vektörüyle kararlı yazılır:
        # ∂(V_air t)/∂Δp = V_air·g/S ve ∂t/∂W = −t·g/S.
        air_displacement = dP - W * t_seg[:, None]
        g_dP = v_air * air_displacement / S[:, None]
        G_P_len = np.zeros_like(P)
        G_P_len[:-1] -= g_dP
        G_P_len[1:] += g_dP
        if shear != 0.0:
            dt_dW = -t_seg[:, None] * air_displacement / S[:, None]
            dt_dz = v_air * np.sum(dt_dW * W, axis=1) * shear / zm
            dt_dz = np.where(0.5 * (P[:-1, 2] + P[1:, 2]) >= 1.0, dt_dz, 0.0)
            G_P_len[:-1, 2] += 0.5 * dt_dz
            G_P_len[1:, 2] += 0.5 * dt_dz

    # (2) PÜRÜZSÜZLÜK terimi: büyük ivme ve jerk cezalandırılır
    w_a, w_j = 0.015 / n_ornek, 0.00022 / n_ornek
    puruzsuzluk = w_a * np.sum(A ** 2) + w_j * np.sum(J ** 2)
    G_Q_smooth = 2.0 * w_a * (d2B.T @ A) + 2.0 * w_j * (d3B.T @ J)

    # (3) ENGEL terimi: engele yaklaştıkça hızla büyüyen yumuşak (softplus) ceza
    aciklik, grad_d = engel_mesafesi_ve_gradyani_3b(P)
    ks = 3.5
    ihlal = (GUVENLIK_PAYI + 0.72) - aciklik  # +0.72 m: Kübik B-spline köşe kesme/salınım payı (10k eğride >= 3.0 m için)
    soft_ihlal = np.logaddexp(0.0, ks * ihlal) / ks
    engel_maliyeti = np.sum(soft_ihlal ** 2) * engel_agirlik
    # softplus fonksiyonunun türevi sigmoiddir; engel gradyanında kullanılır
    sigmoid = 1.0 / (1.0 + np.exp(-np.clip(ks * ihlal, -60.0, 60.0)))
    G_P_obs = (-2.0 * engel_agirlik * soft_ihlal * sigmoid)[:, None] * grad_d

    # (4) EĞRİLİK terimi: kappa = |V x A| / |V|^3 ; keskin dönüşler cezalandırılır
    w_k = 55.0 / n_ornek
    v_norm_sq = np.sum(V ** 2, axis=1)
    v_norm = np.sqrt(v_norm_sq) + 1e-4
    C = np.cross(V, A)
    kappa_sq = np.sum(C ** 2, axis=1) / (v_norm ** 6)
    egrilik_maliyeti = w_k * np.sum(kappa_sq)

    # Eğrilik teriminin hıza ve ivmeye göre türevleri (zincir kuralı)
    dL_dC = (2.0 * w_k / (v_norm ** 6))[:, None] * C
    G_V_k = np.cross(A, dL_dC) - (6.0 * w_k * kappa_sq / (v_norm * np.sqrt(v_norm_sq + 1e-12)))[:, None] * V
    G_A_k = np.cross(dL_dC, V)

    # Dört terimin gradyanları matris devrikleriyle kontrol noktalarına taşınıp toplanır
    G_Q = (B.T @ (G_P_len + G_P_obs)) + G_Q_smooth + (d1B.T @ G_V_k) + (d2B.T @ G_A_k)
    maliyet = float(uzunluk + puruzsuzluk + engel_maliyeti + egrilik_maliyeti)
    return maliyet, G_Q[1:-1].flatten()


# GÖREV: Sınıra dayanmış bir değişkeni daha da dışarı itecek gradyan bileşenlerini sıfırlar.
def _proj_grad(x: np.ndarray, g: np.ndarray, lb: np.ndarray, ub: np.ndarray) -> np.ndarray:
    pg = g.copy()
    pg[(x <= lb + 1e-12) & (g > 0)] = 0.0
    pg[(x >= ub - 1e-12) & (g < 0)] = 0.0
    return pg


# GÖREV: L-BFGS mantığının elle yazılmış eğitim sürümü. Ana sonuçlarda SciPy kullanılır; bu yalnızca testlerde çalışır.
def lbfgs_b_sifirdan(fn_ve_grad, x0: np.ndarray, lb: np.ndarray, ub: np.ndarray, m: int = 10, maxiter: int = 130, gtol: float = 1e-5, ftol: float = 1e-9):
    """Eğitim/test amaçlı kutu kısıtlı L-BFGS benzeri çözücü (ana akışta yontem='lbfgs' SciPy L-BFGS-B kullanır)."""
    x = np.clip(x0.copy(), lb, ub)
    f, g = fn_ve_grad(x)
    gecmis = [f]
    s_hist, y_hist, rho_hist = [], [], []

    # --- İTERASYON DÖNGÜSÜ ---
    for _ in range(maxiter):
        pg = _proj_grad(x, g, lb, ub)
        if np.linalg.norm(pg, ord=np.inf) < gtol:
            break

        # İki döngülü özyineleme: son m adımdan H * gradyan çarpımını, H'yi kurmadan hesaplar
        q = pg.copy()
        alphas = []
        for s, y, rho in reversed(list(zip(s_hist, y_hist, rho_hist))):
            a = rho * np.dot(s, q)
            alphas.append(a)
            q = q - a * y

        if y_hist:
            gamma = np.dot(s_hist[-1], y_hist[-1]) / (np.dot(y_hist[-1], y_hist[-1]) + 1e-16)
            r = gamma * q
        else:
            r = q / (np.linalg.norm(q) + 1.0)

        for (s, y, rho), a in zip(zip(s_hist, y_hist, rho_hist), reversed(alphas)):
            b = rho * np.dot(y, r)
            r = r + s * (a - b)

        # Arama yönü: eğrilikle düzeltilmiş gradyanın tersi
        d = -r
        if np.dot(d, pg) >= 0:
            d = -pg

        # Çizgi araması: maliyet yeterince düşene kadar adımı yarıya indir (Armijo koşulu)
        alpha, c1, kabul = 1.0, 1e-4, False
        for _ in range(25):
            x_yeni = np.clip(x + alpha * d, lb, ub)
            f_yeni, g_yeni = fn_ve_grad(x_yeni)
            if f_yeni <= f + c1 * np.dot(g, x_yeni - x):
                kabul = True
                break
            alpha *= 0.5
        if not kabul:
            break

        # Hafızayı güncelle: s = konumdaki değişim, y = gradyandaki değişim
        s_k, y_k = x_yeni - x, g_yeni - g
        sy = np.dot(s_k, y_k)
        if sy > 1e-10 * np.linalg.norm(s_k) * np.linalg.norm(y_k):
            if len(s_hist) >= m:
                s_hist.pop(0); y_hist.pop(0); rho_hist.pop(0)
            s_hist.append(s_k); y_hist.append(y_k); rho_hist.append(1.0 / sy)

        # Maliyet artık neredeyse hiç düşmüyorsa yakınsamıştır, dur
        rel_f = abs(f - f_yeni) / max(abs(f), abs(f_yeni), 1.0)
        x, f, g = x_yeni, f_yeni, g_yeni
        gecmis.append(f)
        if rel_f < ftol:
            break

    return x, gecmis


# GÖREV: Karşılaştırma yöntemi 1. Düz gradyan inişi: ters gradyan yönünde, Armijo ile seçilen adım.
def armijo_gd_sifirdan(fn_ve_grad, x0: np.ndarray, lb: np.ndarray, ub: np.ndarray, maxiter: int = 130, gtol: float = 1e-5):
    """Armijo geri izlemeli doğrusal aramalı kutu kısıtlı Gradyan İnişi."""
    x = np.clip(x0.copy(), lb, ub)
    f, g = fn_ve_grad(x)
    gecmis = [f]

    for _ in range(maxiter):
        pg = _proj_grad(x, g, lb, ub)
        if np.linalg.norm(pg, ord=np.inf) < gtol:
            break
        alpha, c1, kabul = 0.5, 1e-4, False
        for _ in range(25):
            x_yeni = np.clip(x - alpha * pg, lb, ub)
            f_yeni, g_yeni = fn_ve_grad(x_yeni)
            if f_yeni <= f + c1 * np.dot(g, x_yeni - x):
                kabul = True
                break
            alpha *= 0.5
        if not kabul:
            break
        x, f, g = x_yeni, f_yeni, g_yeni
        gecmis.append(f)
    return x, gecmis


# GÖREV: Karşılaştırma yöntemi 2. Nesterov: momentumla ilerler, gradyanı gideceği noktada ölçer.
def nesterov_sifirdan(fn_ve_grad, x0: np.ndarray, lb: np.ndarray, ub: np.ndarray, lr: float = 0.015, mu: float = 0.85, maxiter: int = 130, gtol: float = 1e-5):
    """Kutu kısıtlı Nesterov Hızlandırılmış Gradyan (NAG)."""
    x = np.clip(x0.copy(), lb, ub)
    v = np.zeros_like(x)
    f, _ = fn_ve_grad(x)
    gecmis = [f]

    for _ in range(maxiter):
        # Momentumun götüreceği noktaya önceden bak
        x_look = np.clip(x + mu * v, lb, ub)
        _, g_look = fn_ve_grad(x_look)
        pg = _proj_grad(x_look, g_look, lb, ub)
        if np.linalg.norm(pg, ord=np.inf) < gtol:
            break
        v_yeni = mu * v - lr * pg
        x_yeni = np.clip(x + v_yeni, lb, ub)
        f_yeni, _ = fn_ve_grad(x_yeni)
        if f_yeni > f * 1.05:
            # Uyarlamalı yeniden başlatma: maliyet %5'ten fazla sıçrarsa x güncellenmez,
            # momentum sıfırlanır ve adım boyu yarıya indirilir.
            v = np.zeros_like(x)
            lr *= 0.5
        else:
            v = x_yeni - x
            x, f = x_yeni, f_yeni
        gecmis.append(f)
    return x, gecmis


# GÖREV: Karşılaştırma yöntemi 3. Adam: her değişken için adım boyunu geçmiş gradyanlara göre ayarlar.
def adam_sifirdan(fn_ve_grad, x0: np.ndarray, lb: np.ndarray, ub: np.ndarray, lr: float = 0.22, beta1: float = 0.9, beta2: float = 0.999, eps: float = 1e-8, maxiter: int = 130, gtol: float = 1e-5):
    """Kutu kısıtlı Adam (Adaptive Moment Estimation) çözücüsü."""
    x = np.clip(x0.copy(), lb, ub)
    m_v = np.zeros_like(x)
    v_v = np.zeros_like(x)
    f, g = fn_ve_grad(x)
    gecmis = [f]

    for t in range(1, maxiter + 1):
        if np.linalg.norm(_proj_grad(x, g, lb, ub), ord=np.inf) < gtol:
            break
        # Gradyanın ve gradyan karesinin hareketli ortalamaları
        m_v = beta1 * m_v + (1.0 - beta1) * g
        v_v = beta2 * v_v + (1.0 - beta2) * (g ** 2)
        m_hat = m_v / (1.0 - beta1 ** t)
        v_hat = v_v / (1.0 - beta2 ** t)
        x = np.clip(x - lr * m_hat / (np.sqrt(v_hat) + eps), lb, ub)
        f, g = fn_ve_grad(x)
        gecmis.append(f)
    return x, gecmis


# GÖREV: Aşama 2'yi çalıştırır. Seçilen çözücüyle (lbfgs / armijo_gd / nesterov / adam) rotayı yumuşatır.
def gradyan_bspline_optimize_et(
    baslangic_ctrl: np.ndarray,
    n_ornek: int = 150,
    engel_agirlik: float = 28.0,
    yontem: str = "lbfgs",
    zorunlu_yakinsama: bool = False,
    return_meta: bool = False,
    ruzgar=None,
    ucus_hizi: float = 10.0,
    ruzgar_kesme: float = 0.0,
    ruzgar_z_ref: float = 10.0,
    maxiter_lbfgs: int = 2000,
):
    """B-spline kontrol noktalarını seçilen analitik gradyan çözücüsüyle pürüzsüzleştirir.
    yontem: 'lbfgs' | 'armijo_gd' | 'nesterov' | 'adam'
    ruzgar: None (rüzgârsız) veya [wx, wy, wz] m/s; verilirse uzunluk yerine rüzgârlı uçuş süresi minimize edilir.
    """
    if yontem == "lbfgs" and (
        isinstance(maxiter_lbfgs, (bool, np.bool_))
        or not isinstance(maxiter_lbfgs, (int, np.integer))
        or maxiter_lbfgs <= 0
    ):
        raise ValueError("maxiter_lbfgs, L-BFGS-B için pozitif bir tam sayı olmalıdır.")
    t0 = time.perf_counter()
    n_ctrl = len(baslangic_ctrl)
    B, d1B, d2B, d3B = bspline_matrisleri_olustur(n_ctrl, derece=3, n_ornek=n_ornek)

    # Değişkenler: uçlar hariç kontrol noktaları; lb/ub saha ve irtifa sınırları
    x0 = baslangic_ctrl[1:-1].flatten()
    lb = np.tile([2.0, 2.0, Z_MIN], n_ctrl - 2)
    ub = np.tile([98.0, 98.0, Z_MAX], n_ctrl - 2)
    fn = lambda x: amac_ve_analitik_gradyan(x, B, d1B, d2B, d3B, engel_agirlik, ruzgar, ucus_hizi, ruzgar_kesme, ruzgar_z_ref)
    lbfgs_meta = None

    # Ana yöntem: SciPy'ın L-BFGS-B çözücüsü
    if yontem == "lbfgs":
        f0, _ = fn(x0)
        gecmis = [float(f0)]
        bounds = list(zip(lb, ub))
        def _cb(xk):
            fk, _ = fn(xk)
            gecmis.append(float(fk))
        # İterasyonları SciPy yürütür: her turda fn çağrılır, maliyet ve gradyan alınır
        res_opt = minimize(
            fn, x0, method="L-BFGS-B", jac=True, bounds=bounds, callback=_cb,
            options={"maxiter": maxiter_lbfgs, "ftol": 1e-9, "gtol": 1e-5, "maxcor": 10}
        )
        lbfgs_meta = {
            "success": bool(res_opt.success),
            "status": int(res_opt.status),
            "nit": int(res_opt.nit),
            "fun": round(float(res_opt.fun), 6),
            "message": str(res_opt.message),
        }
        if not np.isfinite(res_opt.fun) or not np.all(np.isfinite(res_opt.x)):
            raise RuntimeError(f"L-BFGS-B olağandışı sonlandı: {res_opt.message}")
        if zorunlu_yakinsama and not res_opt.success:
            raise RuntimeError(f"L-BFGS-B yakınsamadı: {res_opt.message}")
        x_opt = res_opt.x
    elif yontem == "armijo_gd":
        x_opt, gecmis = armijo_gd_sifirdan(fn, x0, lb, ub, maxiter=130)
    elif yontem == "nesterov":
        x_opt, gecmis = nesterov_sifirdan(fn, x0, lb, ub, maxiter=130)
    elif yontem == "adam":
        x_opt, gecmis = adam_sifirdan(fn, x0, lb, ub, maxiter=130)
    else:
        raise ValueError(f"Bilinmeyen gradyan yöntemi: {yontem}")

    sure = time.perf_counter() - t0
    Q_opt = np.vstack([BASLANGIC, x_opt.reshape(n_ctrl - 2, 3), HEDEF])
    if return_meta:
        return Q_opt, B @ Q_opt, d1B @ Q_opt, d2B @ Q_opt, d3B @ Q_opt, gecmis, sure, lbfgs_meta
    return Q_opt, B @ Q_opt, d1B @ Q_opt, d2B @ Q_opt, d3B @ Q_opt, gecmis, sure



@lru_cache(maxsize=8)
# GÖREV: 10.000 noktalı B-spline matrisini bir kez kurup önbellekte tutar.
def _bspline_yogun_matris(n_ctrl: int, n_yogun: int = 10000):
    B_yogun, _, _, _ = bspline_matrisleri_olustur(n_ctrl, derece=3, n_ornek=n_yogun)
    return B_yogun


# GÖREV: Güvenlik kapısı. Rota engellere gerçekten en az 3 m uzak mı? Optimizasyona güvenmeden ayrıca ölçer.
def guvenlik_kabul_kontrolu(noktalar_veya_Q, bspline=True, guvenlik_payi=GUVENLIK_PAYI, n_yogun=10000, adaptif_alt_bolum=8, belirsizlik_payi_m=0.0):
    """Optimizasyon sonrası zorunlu güvenlik kabul kapısı ve adaptif segment-tabanlı çarpışma kontrolü.

    10.000 yoğun nokta üzerinde minimum engel açıklığını hesaplar; güvenlik sınırına yakın
    (d < guvenlik_payi + 1.0 m) tüm kritik eğri/çokgen segmentlerini vektörel alt-örnekleyerek
    (adaptif rafinasyon) ara noktalardaki olası ihlalleri de denetler.
    adaptif_alt_bolum=0 yalnızca temel yoğun örnekleme kontrolünü yapar. Ek olarak,
    her B-spline düğüm aralığı veya poligon segmenti Lipschitz hız üst sınırıyla
    sürekli olarak sertifikalandırılır; derinlik/bütçe yetmezse rota reddedilir.
    belirsizlik_payi_m, kullanıcı tarafından sağlanan toplam konum + harita geometri
    belirsizliği üst sınırıdır ve nominal açıklıktan düşülür. Varsayılanı sıfırdır.
    """
    if isinstance(guvenlik_payi, (bool, np.bool_)) or not isinstance(guvenlik_payi, (int, float, np.integer, np.floating)) or not np.isfinite(guvenlik_payi) or guvenlik_payi <= 0:
        raise ValueError("guvenlik_payi pozitif ve sonlu olmalıdır.")
    if isinstance(belirsizlik_payi_m, (bool, np.bool_)) or not isinstance(belirsizlik_payi_m, (int, float, np.integer, np.floating)) or not np.isfinite(belirsizlik_payi_m) or belirsizlik_payi_m < 0:
        raise ValueError("belirsizlik_payi_m negatif olmayan sonlu bir sayı olmalıdır.")
    belirsizlik_payi_m = float(belirsizlik_payi_m)
    if isinstance(n_yogun, (bool, np.bool_)) or not isinstance(n_yogun, (int, np.integer)) or n_yogun < 2:
        raise ValueError("n_yogun en az 2 olan bir tam sayı olmalıdır.")
    if isinstance(adaptif_alt_bolum, (bool, np.bool_)) or not isinstance(adaptif_alt_bolum, (int, np.integer)) or adaptif_alt_bolum < 0:
        raise ValueError("adaptif_alt_bolum negatif olmayan bir tam sayı olmalıdır.")
    if bspline:
        B_yogun = _bspline_yogun_matris(len(noktalar_veya_Q), n_yogun)
        P = B_yogun @ noktalar_veya_Q
    else:
        P = cokgen_ornekle(noktalar_veya_Q, n_ornek=n_yogun)

    if not ENGELLER:
        surekli = (
            check_bspline_continuous_safety(
                noktalar_veya_Q, ENGELLER, guvenlik_payi,
                uncertainty_margin_m=belirsizlik_payi_m,
            )
            if bspline
            else check_polyline_continuous_safety(
                noktalar_veya_Q, ENGELLER, guvenlik_payi,
                uncertainty_margin_m=belirsizlik_payi_m,
            )
        )
        return {
            "min_aciklik_m": None,
            "belirsizlik_payi_m": belirsizlik_payi_m,
            "belirsizlik_duzeltilmis_min_aciklik_m": None,
            "carpisma_yok": True,
            "guvenlik_3m_saglandi": True,
            "kabul_edildi": bool(surekli["safe"]),
            "degerlendirilen_nokta": int(len(P)),
            "surekli_dogrulama": surekli,
            "surekli_guvenlik_saglandi": bool(surekli["safe"]),
            "surekli_degerlendirilen_nokta": int(surekli["evaluated_points"]),
        }

    d_yogun = engel_mesafesi_3b(P)
    min_c = float(np.min(d_yogun))
    toplam_nokta = int(len(P))

    # Kritik segmentlerde vektörel adaptif alt-örnekleme (segment-tabanlı ek kontrol)
    # Sınıra yakın parçaları daha sık örnekle: iki nokta arasında kaçan bir ihlal olmasın
    kritik_mask = np.minimum(d_yogun[:-1], d_yogun[1:]) < (guvenlik_payi + 1.0)
    kritik_idx = np.where(kritik_mask)[0]
    if len(kritik_idx) > 0 and adaptif_alt_bolum > 0:
        alphas = np.linspace(0.0, 1.0, adaptif_alt_bolum + 2)[1:-1]
        if bspline:
            n_ctrl = len(noktalar_veya_Q)
            derece = 3
            n_ic = n_ctrl - derece - 1
            dugumler = np.concatenate([
                np.zeros(derece + 1),
                np.linspace(0.0, 1.0, n_ic + 2)[1:-1],
                np.ones(derece + 1),
            ])
            u_grid = np.linspace(0.0, 1.0, n_yogun)
            u0 = u_grid[kritik_idx][:, None]
            u1 = u_grid[kritik_idx + 1][:, None]
            u_all = (u0 + (u1 - u0) * alphas[None, :]).ravel()
            P_alt = BSpline(dugumler, noktalar_veya_Q, derece)(u_all)
        else:
            p0 = P[kritik_idx][:, None, :]
            p1 = P[kritik_idx + 1][:, None, :]
            P_alt = ((1.0 - alphas[None, :, None]) * p0 + alphas[None, :, None] * p1).reshape(-1, 3)

        min_alt = float(np.min(engel_mesafesi_3b(P_alt)))
        min_c = min(min_c, min_alt)
        toplam_nokta += int(len(P_alt))

    # Dense/adaptive samples are useful diagnostics but cannot, alone, prove
    # that no short collision exists between samples. Certify every knot span
    # (B-spline) or every full line segment (polyline) using a Lipschitz bound.
    surekli = (
        check_bspline_continuous_safety(
            noktalar_veya_Q, ENGELLER, guvenlik_payi,
            uncertainty_margin_m=belirsizlik_payi_m,
        )
        if bspline
        else check_polyline_continuous_safety(
            noktalar_veya_Q, ENGELLER, guvenlik_payi,
            uncertainty_margin_m=belirsizlik_payi_m,
        )
    )
    surekli_min = surekli["min_sampled_clearance_m"]
    if surekli_min is not None and np.isfinite(surekli_min):
        min_c = min(min_c, float(surekli_min))
    # Keep min_aciklik_m as the measured dense/adaptive sample minimum.
    # The conservative mathematical lower bound remains separately available
    # as surekli_dogrulama["certified_min_clearance_m"].
    surekli_guvenli = bool(surekli["safe"])
    belirsizlik_duzeltilmis_min_aciklik = min_c - belirsizlik_payi_m
    kabul = bool(
        belirsizlik_duzeltilmis_min_aciklik >= guvenlik_payi
        and surekli_guvenli
    )
    return {
        "min_aciklik_m": round(min_c, 4),
        "belirsizlik_payi_m": belirsizlik_payi_m,
        "belirsizlik_duzeltilmis_min_aciklik_m": round(
            belirsizlik_duzeltilmis_min_aciklik, 4
        ),
        "carpisma_yok": bool(
            belirsizlik_duzeltilmis_min_aciklik > 0.0 and surekli_guvenli
        ),
        "guvenlik_3m_saglandi": kabul,
        "kabul_edildi": kabul,
        "degerlendirilen_nokta": toplam_nokta,
        "surekli_dogrulama": surekli,
        "surekli_guvenlik_saglandi": surekli_guvenli,
        "surekli_degerlendirilen_nokta": int(surekli["evaluated_points"]),
    }


# GÖREV: Raporlanan sayıları hesaplar: uzunluk, açıklık, dönüş açısı, eğrilik, ivme, jerk.
def metrik_hesapla(noktalar, V=None, A=None, J=None, ham_waypointler=None):
    """Rota uzunluğu, engel açıklığı, dönüş açısı, eğrilik ve parametrik türev büyüklüklerini hesaplar.

    Not: B-spline eğrilerinde V, A, J normalize u in [0,1] parametresine göre türevlerdir
    (fiziksel m/s^2 veya m/s^3 değil, parametrik düzgünlük göstergeleridir).
    Parçalı doğrusal PSO/GA rotalarında dönüş açısı doğrudan ham_waypointler üzerinden
    hesaplanır; eğrilik ise ayrık sayısal yaklaşımdır (discrete curvature proxy).
    """
    farklar = np.diff(noktalar, axis=0)
    ds = np.linalg.norm(farklar, axis=1)
    uzunluk = float(np.sum(ds))
    min_aciklik = float(np.min(engel_mesafesi_3b(noktalar)))

    aci_kaynak = ham_waypointler if ham_waypointler is not None else noktalar
    wp_farklar = np.diff(aci_kaynak, axis=0)
    wp_ds = np.linalg.norm(wp_farklar, axis=1)
    acilar = []
    for i in range(len(wp_farklar) - 1):
        n1, n2 = wp_ds[i], wp_ds[i + 1]
        if n1 > 1e-6 and n2 > 1e-6:
            c = np.clip(np.dot(wp_farklar[i], wp_farklar[i + 1]) / (n1 * n2), -1.0, 1.0)
            acilar.append(np.rad2deg(np.arccos(c)))
    maks_donus = float(np.max(acilar)) if acilar else 0.0

    if V is None or A is None or J is None:
        du = 1.0 / max(1, len(noktalar) - 1)
        V = np.gradient(noktalar, du, axis=0)
        A = np.gradient(V, du, axis=0)
        J = np.gradient(A, du, axis=0)

    hiz_norm = np.linalg.norm(V, axis=1) + 1e-6
    kappa = np.linalg.norm(np.cross(V, A), axis=1) / (hiz_norm ** 3)
    acc_rms = float(np.sqrt(np.mean(np.sum(A ** 2, axis=1))))
    return {
        "uzunluk_m": round(uzunluk, 2),
        "min_aciklik_m": round(min_aciklik, 2),
        "maks_donus_deg": round(maks_donus, 2),
        "maks_egrilik": round(float(np.max(kappa)), 4),
        "ort_egrilik": round(float(np.mean(kappa)), 4),
        "acc_rms": round(acc_rms, 2),
        "jerk_kare_ort": round(float(np.mean(np.sum(J ** 2, axis=1))), 1),
    }


# GÖREV: Uçtan uca hibrit akış: PSO -> L-BFGS-B -> güvenlik kontrolü.
# Rota güvenli çıkmazsa daha çok parçacık ve daha yüksek engel cezasıyla yeniden dener.
def hibrit_guvenli_rota_uret(
    tohum: int = _DEFAULT_SEED,
    baslangic_engel_agirlik: float = 28.0,
    baslangic_parcacik: int = 60,
    n_iter_pso: int = 120,
    n_ctrl: int = 20,
    max_deneme: int = 4,
    guvenlik_payi: float = GUVENLIK_PAYI,
    pso_guvenlik_hedefi: float = GUVENLIK_PAYI,
    zorunlu_kabul: bool = True,
):
    """Hibrit PSO + L-BFGS-B rotasını üretir; güvenlik kapısı başarısız olursa
    engel cezasını ve parçacık sayısını artırarak otomatik yeniden optimizasyon yapar.

    Varsayılan olarak zorunlu_kabul=True'dur: tüm denemeler başarısız olursa RuntimeError fırlatılır.
    Deneysel analiz için zorunlu_kabul=False verildiğinde en yüksek açıklıklı
    aday döndürülür; çağıran kod sonuc['kabul']['kabul_edildi'] (veya sonuc['guvenli'])
    alanını mutlaka kontrol etmelidir. zorunlu_kabul=True verilirse güvenli rota
    bulunamadığında RuntimeError fırlatılır.
    pso_guvenlik_hedefi, küresel PSO taslağındaki engel cezasının hedef açıklığını belirler.
    Adil yöntem karşılaştırmalarında bu değer, karşılaştırılan PSO taban çizgisiyle aynı verilmelidir."""
    if isinstance(max_deneme, bool) or not isinstance(max_deneme, (int, np.integer)) or int(max_deneme) < 1:
        raise ValueError(f"max_deneme en az 1 olan bir tam sayı olmalıdır (verilen: {max_deneme!r}).")
    en_iyi = None
    toplam_opt_sure = 0.0
    toplam_grad_sure = 0.0
    toplam_guvenlik_sure = 0.0
    # --- KURTARMA DÖNGÜSÜ: her deneme öncekinden daha güçlü ayarlarla yapılır ---
    for deneme in range(int(max_deneme)):
        aktif_tohum = int(tohum) + deneme * 17
        aktif_parcacik = int(baslangic_parcacik) + deneme * 20
        aktif_w_obs = float(baslangic_engel_agirlik) if deneme == 0 else max(float(baslangic_engel_agirlik) * (2.0 ** deneme), 28.0 * (1.5 ** (deneme - 1)))

        # Aşama 1: PSO ile taslak rota
        np.random.seed(aktif_tohum)
        wps_pso, hist_pso, t_pso = pso_calistir(
            n_wp=6, n_parcacik=aktif_parcacik, n_iter=n_iter_pso,
            guvenlik_hedefi=pso_guvenlik_hedefi,
        )
        # Aşama 2: taslağı 20 kontrol noktasına çevir ve L-BFGS-B ile yumuşat
        pso_ctrl = cokgen_ornekle(wps_pso, n_ornek=n_ctrl)
        Q_hyb, P_hyb, V_hyb, A_hyb, J_hyb, hist_hyb, t_grad, lbfgs_meta = gradyan_bspline_optimize_et(
            pso_ctrl, engel_agirlik=aktif_w_obs, yontem="lbfgs", return_meta=True
        )

        # Son adım: güvenlik kapısından geçir
        t_guv0 = time.perf_counter()
        kabul = guvenlik_kabul_kontrolu(Q_hyb, bspline=True, guvenlik_payi=guvenlik_payi)
        t_guv = time.perf_counter() - t_guv0

        toplam_opt_sure += t_pso + t_grad
        toplam_grad_sure += t_grad
        toplam_guvenlik_sure += t_guv
        toplam_pipeline_sure = toplam_opt_sure + toplam_guvenlik_sure

        aday = {
            "Q": Q_hyb,
            "P": P_hyb,
            "V": V_hyb,
            "A": A_hyb,
            "J": J_hyb,
            "wps_pso": wps_pso,
            "kabul": kabul,
            "guvenli": bool(kabul["kabul_edildi"]),
            "deneme_sayisi": deneme + 1,
            "kullanilan_w_obs": aktif_w_obs,
            "kullanilan_tohum": aktif_tohum,
            "sure_s": toplam_opt_sure,
            "optimization_time_s": toplam_opt_sure,
            "safety_check_time_s": toplam_guvenlik_sure,
            "total_pipeline_time_s": toplam_pipeline_sure,
            "son_deneme_sure_s": t_pso + t_grad,
            "grad_time_s": t_grad,
            "toplam_grad_time_s": toplam_grad_sure,
            "lbfgs_meta": lbfgs_meta,
        }
        if en_iyi is None or kabul["min_aciklik_m"] > en_iyi["kabul"]["min_aciklik_m"]:
            en_iyi = aday
        # Güvenliyse hemen dön, değilse bir sonraki denemeye geç
        if kabul["kabul_edildi"]:
            return aday
    if zorunlu_kabul:
        raise RuntimeError(
            f"Güvenlik kabul kapısı {max_deneme} denemede sağlanamadı "
            f"(en iyi açıklık: {en_iyi['kabul']['min_aciklik_m']:.4f} m < {guvenlik_payi:.2f} m)."
        )
    en_iyi["sure_s"] = toplam_opt_sure
    en_iyi["en_iyi_deneme_no"] = int(en_iyi["deneme_sayisi"])
    en_iyi["deneme_sayisi"] = int(max_deneme)
    en_iyi["optimization_time_s"] = toplam_opt_sure
    en_iyi["safety_check_time_s"] = toplam_guvenlik_sure
    en_iyi["total_pipeline_time_s"] = toplam_opt_sure + toplam_guvenlik_sure
    en_iyi["toplam_grad_time_s"] = toplam_grad_sure
    return en_iyi


# GÖREV: 8 yöntemi aynı sahada çalıştırıp sonuçları tek tabloda toplar (istenirse JSON/CSV yazar).
def tum_yontemleri_karsilastir(cikti_dizini: str | None = None, pso_sonuc=None, grad_sonuc=None, hibrit_sonuc=None):
    """Tekil yöntemler ile PSO/GA + (L-BFGS-B, Armijo GD, Nesterov, Adam) hibritlerini adil ağırlıklarla (w=28.0) kıyaslar."""
    np.random.seed(_DEFAULT_SEED)
    n_ctrl = 20
    sonuclar = {}

    # Yöntem 1: yalnızca gradyan (düz çizgiden başlar)
    if grad_sonuc is None:
        duz_ctrl = np.linspace(BASLANGIC, HEDEF, n_ctrl)
        Q_pg, P_pg, V_pg, A_pg, J_pg, _, t_pg, _pg_lbfgs_meta = gradyan_bspline_optimize_et(duz_ctrl, engel_agirlik=28.0, yontem="lbfgs", return_meta=True)
    else:
        Q_pg, P_pg, V_pg, A_pg, J_pg, t_pg, _pg_lbfgs_meta = grad_sonuc
    kabul_pg = guvenlik_kabul_kontrolu(Q_pg, bspline=True)
    m10k_pg = kabul_pg["min_aciklik_m"]
    sonuclar["Sadece Gradyan (L-BFGS-B)"] = {
        **metrik_hesapla(P_pg, V_pg, A_pg, J_pg),
        "min_aciklik_10k_m": round(m10k_pg, 4),
        "guvenlik_3m_saglandi": bool(m10k_pg >= GUVENLIK_PAYI),
        "egri_tipi": "bspline_c2",
        "sure_s": round(t_pg, 3),
        "lbfgs_meta": _pg_lbfgs_meta,
    }

    # Yöntem 2: yalnızca PSO
    if pso_sonuc is None:
        np.random.seed(_DEFAULT_SEED)
        wps_pso, _, t_pso = pso_calistir(n_wp=6, n_parcacik=60, n_iter=120)
    else:
        wps_pso, t_pso = pso_sonuc
    P_pso = cokgen_ornekle(wps_pso, n_ornek=150)
    kabul_pso = guvenlik_kabul_kontrolu(wps_pso, bspline=False)
    m10k_pso = kabul_pso["min_aciklik_m"]
    sonuclar["Sadece PSO"] = {
        **metrik_hesapla(P_pso, ham_waypointler=wps_pso),
        "min_aciklik_10k_m": round(m10k_pso, 4),
        "guvenlik_3m_saglandi": bool(m10k_pso >= GUVENLIK_PAYI),
        "egri_tipi": "discrete_proxy (parcali_dogrusal)",
        "sure_s": round(t_pso, 3),
    }

    np.random.seed(_DEFAULT_SEED)
    # Yöntem 3: yalnızca GA
    wps_ga, _, t_ga = ga_calistir(n_wp=6, n_birey=60, n_nesil=120)
    P_ga = cokgen_ornekle(wps_ga, n_ornek=150)
    kabul_ga = guvenlik_kabul_kontrolu(wps_ga, bspline=False)
    m10k_ga = kabul_ga["min_aciklik_m"]
    sonuclar["Sadece GA (Genetik Alg.)"] = {
        **metrik_hesapla(P_ga, ham_waypointler=wps_ga),
        "min_aciklik_10k_m": round(m10k_ga, 4),
        "guvenlik_3m_saglandi": bool(m10k_ga >= GUVENLIK_PAYI),
        "egri_tipi": "discrete_proxy (parcali_dogrusal)",
        "sure_s": round(t_ga, 3),
    }

    # Yöntem 4-7: aynı PSO taslağı üzerinde dört farklı gradyan çözücüsü
    pso_ctrl = cokgen_ornekle(wps_pso, n_ornek=n_ctrl)
    for ad, kod in [
        ("Hibrit (PSO + Armijo GD)", "armijo_gd"),
        ("Hibrit (PSO + Nesterov)", "nesterov"),
        ("Hibrit (PSO + Adam)", "adam"),
        ("Hibrit (PSO + L-BFGS-B)", "lbfgs"),
    ]:
        if kod == "lbfgs" and hibrit_sonuc is not None:
            Q_h, P_h, V_h, A_h, J_h, t_h, lbfgs_meta_h = hibrit_sonuc
        else:
            Q_h, P_h, V_h, A_h, J_h, _, t_h, lbfgs_meta_h = gradyan_bspline_optimize_et(pso_ctrl, engel_agirlik=28.0, yontem=kod, return_meta=True)
        kabul_h = guvenlik_kabul_kontrolu(Q_h, bspline=True)
        m10k_h = kabul_h["min_aciklik_m"]
        entry_h = {
            **metrik_hesapla(P_h, V_h, A_h, J_h),
            "min_aciklik_10k_m": round(m10k_h, 4),
            "guvenlik_3m_saglandi": bool(m10k_h >= GUVENLIK_PAYI),
            "egri_tipi": "bspline_c2",
            "sure_s": round(t_pso + t_h, 3),
        }
        if kod == "lbfgs":
            entry_h["lbfgs_meta"] = lbfgs_meta_h
        sonuclar[ad] = entry_h

    # Yöntem 8: GA taslağı + L-BFGS-B
    ga_ctrl = cokgen_ornekle(wps_ga, n_ornek=n_ctrl)
    Q_gah, P_gah, V_gah, A_gah, J_gah, _, t_gah, lbfgs_meta_gah = gradyan_bspline_optimize_et(ga_ctrl, engel_agirlik=28.0, yontem="lbfgs", return_meta=True)
    kabul_gah = guvenlik_kabul_kontrolu(Q_gah, bspline=True)
    m10k_gah = kabul_gah["min_aciklik_m"]
    sonuclar["Hibrit (GA + L-BFGS-B)"] = {
        **metrik_hesapla(P_gah, V_gah, A_gah, J_gah),
        "min_aciklik_10k_m": round(m10k_gah, 4),
        "guvenlik_3m_saglandi": bool(m10k_gah >= GUVENLIK_PAYI),
        "egri_tipi": "bspline_c2",
        "sure_s": round(t_ga + t_gah, 3),
        "lbfgs_meta": lbfgs_meta_gah,
    }

    # Klasör verildiyse sonuçları dosyaya yaz
    if cikti_dizini:
        os.makedirs(cikti_dizini, exist_ok=True)
        with open(os.path.join(cikti_dizini, "all_optimizers_summary.json"), "w", encoding="utf-8") as f:
            json.dump(sonuclar, f, ensure_ascii=False, indent=2)
        with open(os.path.join(cikti_dizini, "all_optimizers_comparison.csv"), "w", encoding="utf-8") as f:
            f.write("method,uzunluk_m,min_aciklik_m,min_aciklik_10k_m,guvenlik_3m_saglandi,maks_donus_deg,maks_egrilik,acc_rms_param,jerk_kare_ort_param,egri_tipi,sure_s\n")
            for k, v in sonuclar.items():
                f.write(
                    f"{k},{v['uzunluk_m']},{v['min_aciklik_m']},{v['min_aciklik_10k_m']},"
                    f"{v['guvenlik_3m_saglandi']},{v['maks_donus_deg']},{v['maks_egrilik']},"
                    f"{v['acc_rms']},{v['jerk_kare_ort']},{v['egri_tipi']},{v['sure_s']}\n"
                )
    return sonuclar


# GÖREV: Ana deneyi (seed = 42) çalıştırır; JSON, CSV ve 4 rapor grafiğini üretir.
def tum_sonuclari_ve_grafikleri_uret(results_dir: str):
    """Tek kaynaktan sim_results.json, comparison.csv ve 4 adet makale grafiği üretir."""
    os.makedirs(results_dir, exist_ok=True)
    fig_dir = os.path.join(results_dir, "figures")
    os.makedirs(fig_dir, exist_ok=True)

    np.random.seed(_DEFAULT_SEED)
    n_ctrl = 20
    duz_ctrl = np.linspace(BASLANGIC, HEDEF, n_ctrl)
    Q_pg, P_pg, V_pg, A_pg, J_pg, hist_pg, t_pg, _pg_lbfgs_meta = gradyan_bspline_optimize_et(duz_ctrl, engel_agirlik=28.0, yontem="lbfgs", return_meta=True)
    m_pg = metrik_hesapla(P_pg, V_pg, A_pg, J_pg)

    np.random.seed(_DEFAULT_SEED)
    wps_pso, hist_pso, t_pso = pso_calistir(n_wp=6, n_parcacik=60, n_iter=120)
    P_pso = cokgen_ornekle(wps_pso, n_ornek=150)
    m_pso = metrik_hesapla(P_pso, ham_waypointler=wps_pso)

    pso_ctrl = cokgen_ornekle(wps_pso, n_ornek=n_ctrl)
    Q_hyb, P_hyb, V_hyb, A_hyb, J_hyb, hist_hyb, t_hyb_grad, _hyb_lbfgs_meta = gradyan_bspline_optimize_et(pso_ctrl, engel_agirlik=28.0, yontem="lbfgs", return_meta=True)
    m_hyb = metrik_hesapla(P_hyb, V_hyb, A_hyb, J_hyb)
    kabul_hyb = guvenlik_kabul_kontrolu(Q_hyb, bspline=True)
    min_hyb_10k = kabul_hyb["min_aciklik_m"]

    # Üç ana yöntemin sonuçlarını JSON yapısına koy
    sim_json = {
        "pure_gradient": {
            "length_m": m_pg["uzunluk_m"], "min_clearance_m": m_pg["min_aciklik_m"],
            "max_turn_deg": m_pg["maks_donus_deg"], "max_curvature": m_pg["maks_egrilik"],
            "mean_curvature": m_pg["ort_egrilik"], "acc_rms_param": m_pg["acc_rms"],
            "jerk_kare_ort_param": m_pg["jerk_kare_ort"], "time_s": round(t_pg, 3),
            "lbfgs_meta": _pg_lbfgs_meta,
        },
        "pure_pso": {
            "length_m": m_pso["uzunluk_m"], "min_clearance_m": m_pso["min_aciklik_m"],
            "max_turn_deg": m_pso["maks_donus_deg"], "max_curvature": m_pso["maks_egrilik"],
            "mean_curvature": m_pso["ort_egrilik"], "acc_rms_param": m_pso["acc_rms"],
            "jerk_kare_ort_param": m_pso["jerk_kare_ort"], "time_s": round(t_pso, 3),
        },
        "hybrid_pso_grad": {
            "length_m": m_hyb["uzunluk_m"], "min_clearance_m": m_hyb["min_aciklik_m"],
            "max_turn_deg": m_hyb["maks_donus_deg"], "max_curvature": m_hyb["maks_egrilik"],
            "mean_curvature": m_hyb["ort_egrilik"], "acc_rms_param": m_hyb["acc_rms"],
            "min_clearance_raw_150_m": round(float(np.min(engel_mesafesi_3b(P_hyb))), 4),
            "min_clearance_10000_m": round(min_hyb_10k, 4),
            "safety_3m_accepted": kabul_hyb["kabul_edildi"],
            "jerk_kare_ort_param": m_hyb["jerk_kare_ort"], "time_s": round(t_pso + t_hyb_grad, 3),
            "grad_time_s": round(t_hyb_grad, 3),
            "lbfgs_meta": _hyb_lbfgs_meta,
        },
    }
    with open(os.path.join(results_dir, "sim_results.json"), "w", encoding="utf-8") as f:
        json.dump(sim_json, f, ensure_ascii=False, indent=2)

    # Ana 3 yöntem için comparison.csv şemasını all_optimizers_comparison.csv ile birebir hizala
    m10k_pg_main = guvenlik_kabul_kontrolu(Q_pg, bspline=True)["min_aciklik_m"]
    m10k_pso_main = guvenlik_kabul_kontrolu(wps_pso, bspline=False)["min_aciklik_m"]
    with open(os.path.join(results_dir, "comparison.csv"), "w", encoding="utf-8") as f:
        f.write("method,uzunluk_m,min_aciklik_m,min_aciklik_10k_m,guvenlik_3m_saglandi,maks_donus_deg,maks_egrilik,acc_rms_param,jerk_kare_ort_param,egri_tipi,sure_s\n")
        for label, d, m10k, etip in [
            ("Sadece Gradyan (L-BFGS-B)", sim_json["pure_gradient"], m10k_pg_main, "bspline_c2"),
            ("Sadece PSO", sim_json["pure_pso"], m10k_pso_main, "discrete_proxy (parcali_dogrusal)"),
            ("Hibrit (PSO + L-BFGS-B)", sim_json["hybrid_pso_grad"], min_hyb_10k, "bspline_c2"),
        ]:
            ok3 = bool(m10k >= GUVENLIK_PAYI)
            f.write(f"{label},{d['length_m']},{d['min_clearance_m']},{m10k},{ok3},{d['max_turn_deg']},{d['max_curvature']},{d['acc_rms_param']},{d['jerk_kare_ort_param']},{etip},{d['time_s']}\n")

    tum_yontemleri_karsilastir(
        results_dir,
        pso_sonuc=(wps_pso, t_pso),
        grad_sonuc=(Q_pg, P_pg, V_pg, A_pg, J_pg, t_pg, _pg_lbfgs_meta),
        hibrit_sonuc=(Q_hyb, P_hyb, V_hyb, A_hyb, J_hyb, t_hyb_grad, _hyb_lbfgs_meta),
    )

    # Şekil 1: 3B Rotalar
    # Çizim: engeller silindir, üç rota farklı renkte
    fig = plt.figure(figsize=(8.2, 6.2), dpi=220)
    ax = fig.add_subplot(111, projection="3d")
    theta = np.linspace(0, 2 * np.pi, 32)
    for cx, cy, r, h in ENGELLER:
        zc = np.linspace(0, h, 2)
        T, Zc = np.meshgrid(theta, zc)
        ax.plot_surface(cx + r * np.cos(T), cy + r * np.sin(T), Zc, alpha=0.28, color="#ef4444", edgecolor="none")
    ax.plot(P_pg[:, 0], P_pg[:, 1], P_pg[:, 2], "r:", lw=2.0, label="Sadece Gradyan (L-BFGS-B)")
    ax.plot(wps_pso[:, 0], wps_pso[:, 1], wps_pso[:, 2], "o--", color="#f59e0b", lw=1.8, ms=4, label="Sadece PSO")
    ax.plot(P_hyb[:, 0], P_hyb[:, 1], P_hyb[:, 2], "-", color="#10b981", lw=2.8, label="Hibrit (PSO + L-BFGS-B)")
    ax.scatter(*BASLANGIC, color="#16a34a", s=70, label="Başlangıç (5,5,8)")
    ax.scatter(*HEDEF, color="#2563eb", s=70, marker="^", label="Hedef (95,95,32)")
    ax.set_xlabel("X (m)"); ax.set_ylabel("Y (m)"); ax.set_zlabel("İrtifa Z (m)")
    ax.set_title("3B İHA Rota Planlama: Yöntem Karşılaştırması")
    ax.legend(loc="upper left", fontsize=8)
    plt.tight_layout()
    plt.savefig(os.path.join(fig_dir, "fig1_3d_trajectories.png"), dpi=220)
    plt.close(fig)

    # Şekil 2: Üstten X-Y İz Düşüm ve İrtifa Profili
    # Çizim: solda kuş bakışı, sağda irtifa profili
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.2, 4.6), dpi=220)
    for cx, cy, r, _ in ENGELLER:
        ax1.add_patch(plt.Circle((cx, cy), r, color="#ef4444", alpha=0.35))
        ax1.add_patch(plt.Circle((cx, cy), r + GUVENLIK_PAYI, color="#f97316", fill=False, ls="--", lw=0.9))
    ax1.plot(P_pg[:, 0], P_pg[:, 1], "r:", lw=1.8, label="Sadece Gradyan")
    ax1.plot(wps_pso[:, 0], wps_pso[:, 1], "o--", color="#f59e0b", lw=1.6, ms=4, label="Sadece PSO")
    ax1.plot(P_hyb[:, 0], P_hyb[:, 1], "-", color="#10b981", lw=2.5, label="Hibrit (PSO + L-BFGS-B)")
    ax1.set_xlim(0, 100); ax1.set_ylim(0, 100); ax1.set_aspect("equal")
    ax1.set_xlabel("X (m)"); ax1.set_ylabel("Y (m)")
    ax1.set_title("(a) Yatay Düzlem (X–Y) ve 3 m Güvenlik Sınırları")
    ax1.grid(True, alpha=0.25); ax1.legend(fontsize=8)

    u_hyb = np.linspace(0, 1, len(P_hyb))
    u_pso = np.linspace(0, 1, len(P_pso))
    ax2.plot(u_hyb, P_pg[:, 2], "r:", lw=1.8, label="Sadece Gradyan")
    ax2.plot(u_pso, P_pso[:, 2], "--", color="#f59e0b", lw=1.8, label="Sadece PSO")
    ax2.plot(u_hyb, P_hyb[:, 2], "-", color="#10b981", lw=2.5, label="Hibrit (PSO + L-BFGS-B)")
    ax2.axhline(Z_MIN, color="gray", ls=":", lw=1); ax2.axhline(Z_MAX, color="gray", ls=":", lw=1)
    ax2.set_xlabel("Normalize Rota İlerlemesi (u)"); ax2.set_ylabel("İrtifa Z (m)")
    ax2.set_title("(b) Dikey İrtifa Profili")
    ax2.grid(True, alpha=0.25); ax2.legend(fontsize=8)
    plt.tight_layout()
    plt.savefig(os.path.join(fig_dir, "fig2_top_and_altitude.png"), dpi=220)
    plt.close(fig)

    # Şekil 3: Eğrilik ve İvme Karşılaştırması
    # Çizim: eğrilik ve ivme profilleri
    dt_p = 1.0 / (len(P_pso) - 1)
    Vp = np.gradient(P_pso, dt_p, axis=0); Ap = np.gradient(Vp, dt_p, axis=0)
    kp_pso = np.linalg.norm(np.cross(Vp, Ap), axis=1) / ((np.linalg.norm(Vp, axis=1) + 1e-6) ** 3)
    kp_hyb = np.linalg.norm(np.cross(V_hyb, A_hyb), axis=1) / ((np.linalg.norm(V_hyb, axis=1) + 1e-6) ** 3)
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.0, 4.2), dpi=220)
    ax1.plot(u_pso, kp_pso, "--", color="#f59e0b", lw=1.5, label="Sadece PSO")
    ax1.plot(u_hyb, kp_hyb, "-", color="#10b981", lw=2.2, label="Hibrit (PSO + L-BFGS-B)")
    ax1.set_xlabel("Normalize Rota İlerlemesi (u)"); ax1.set_ylabel("Eğrilik κ (m⁻¹)")
    ax1.set_title("(a) 3B Eğrilik Profili"); ax1.grid(True, alpha=0.25); ax1.legend(fontsize=8)

    ax2.plot(u_pso, np.linalg.norm(Ap, axis=1), "--", color="#f59e0b", lw=1.5, label="Sadece PSO")
    ax2.plot(u_hyb, np.linalg.norm(A_hyb, axis=1), "-", color="#10b981", lw=2.2, label="Hibrit (PSO + L-BFGS-B)")
    ax2.set_xlabel("Normalize Rota İlerlemesi (u)"); ax2.set_ylabel("Parametrik İvme ||p''(u)||")
    ax2.set_title("(b) Parametrik Düzgünlük (||p''(u)|| Normu)"); ax2.grid(True, alpha=0.25); ax2.legend(fontsize=8)
    plt.tight_layout()
    plt.savefig(os.path.join(fig_dir, "fig3_curvature_and_smoothness.png"), dpi=220)
    plt.close(fig)

    # Şekil 4: Yakınsama (Çift Ölçek) ve İyileşme Oranları
    # Çizim: solda iki aşamanın yakınsama eğrileri, sağda karşılaştırma çubukları
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.4, 4.3), dpi=220)
    l1 = ax1.plot(range(len(hist_pso)), hist_pso, color="#f59e0b", lw=2.0, label="Aşama 1: PSO Maliyeti (Sol Eksen)")
    ax1.set_xlabel("İterasyon (Aşama 1: PSO | Aşama 2: L-BFGS-B)"); ax1.set_ylabel("PSO Amaç Fonksiyonu", color="#b45309")
    ax1.tick_params(axis="y", labelcolor="#b45309")
    ax1_r = ax1.twinx()
    l2 = ax1_r.plot(range(len(hist_pso), len(hist_pso) + len(hist_hyb)), hist_hyb, color="#10b981", lw=2.2, label="Aşama 2: L-BFGS-B Maliyeti (Sağ Eksen)")
    ax1_r.set_ylabel("L-BFGS-B B-Spline Maliyeti", color="#047857")
    ax1_r.tick_params(axis="y", labelcolor="#047857")
    ax1.set_title("(a) İki Aşamalı Yakınsama (Farklı Amaç Fonksiyonları — Ayrı Ölçek)", fontsize=9.2)
    ax1.grid(True, alpha=0.25)
    lines = l1 + l2
    ax1.legend(lines, [ln.get_label() for ln in lines], loc="upper right", fontsize=7.5)

    cats = ["Maks. Dönüş\n(Waypoint)", "Maks. Eğrilik\n(Proxy -> C2)", "Param. İvme\nRMS ||p''(u)||", "Param. Jerk²\n||p'''(u)||²"]
    drops = [
        (m_pso["maks_donus_deg"] - m_hyb["maks_donus_deg"]) / m_pso["maks_donus_deg"] * 100.0,
        (m_pso["maks_egrilik"] - m_hyb["maks_egrilik"]) / m_pso["maks_egrilik"] * 100.0,
        (m_pso["acc_rms"] - m_hyb["acc_rms"]) / m_pso["acc_rms"] * 100.0,
        (m_pso["jerk_kare_ort"] - m_hyb["jerk_kare_ort"]) / m_pso["jerk_kare_ort"] * 100.0,
    ]
    bars = ax2.bar(cats, drops, color=["#10b981", "#0ea5e9", "#6366f1", "#8b5cf6"])
    for b, val in zip(bars, drops):
        ax2.text(b.get_x() + b.get_width() / 2, val + 1.5, f"%{val:.3f}" if val > 99.9 else f"%{val:.1f}", ha="center", fontsize=8.5, fontweight="bold")
    len_diff_pct = (m_hyb["uzunluk_m"] - m_pso["uzunluk_m"]) / m_pso["uzunluk_m"] * 100.0
    ax2.text(0.5, 0.92, f"Rota Uzunluğu: {m_pso['uzunluk_m']:.2f} m -> {m_hyb['uzunluk_m']:.2f} m ({len_diff_pct:+.2f}% — pratikte değişmedi)",
             transform=ax2.transAxes, ha="center", fontsize=7.6, bbox=dict(boxstyle="round,pad=0.25", fc="#f8fafc", ec="#cbd5e1"))
    ax2.set_ylim(0, 118); ax2.set_ylabel("Düşüş Oranı (%)")
    ax2.set_title("(b) Sadece PSO'ya Göre Geometrik/Parametrik Düşüş", fontsize=9.2)
    ax2.grid(True, axis="y", alpha=0.25)
    plt.tight_layout()
    plt.savefig(os.path.join(fig_dir, "fig4_convergence_and_metrics.png"), dpi=220)
    plt.close(fig)
    return sim_json


# GÖREV: Dosya doğrudan çalıştırılınca 8 yöntemin sonucunu ekrana yazdırır.
def main():
    """Hızlı konsol karşılaştırması yapar (dosya üretmez; results/ için experiments/run_all.py kullanın)."""
    sonuclar = tum_yontemleri_karsilastir()
    print("\n--- 3B İHA ROTA PLANLAMA: TÜM YÖNTEMLERİN KARŞILAŞTIRMASI ---")
    for ad, m in sonuclar.items():
        print(f"{ad:26s} | {m}")


if __name__ == "__main__":
    main()
