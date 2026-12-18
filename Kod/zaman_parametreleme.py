"""Geometrik 3B rotayı translasyonel hız profiliyle zaman parametreler.

Bu modül uçuş dinamiği/denetleyici modeli değildir. Çıktı, seçilen limitlere göre
örneklenmiş geometrik rota üzerinde bir kinematik zamanlama tahminidir.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import numpy as np


@dataclass(frozen=True)
class KinematikSinirlar:
    """Kullanıcı tarafından sağlanan translasyonel limitler (SI birimleri)."""

    maks_hiz_mps: float = 10.0
    maks_dikey_hiz_mps: float = 3.0
    maks_ivme_mps2: float = 4.0
    maks_jerk_mps3: float = 8.0
    maks_yanal_ivme_mps2: float = 3.0

    def __post_init__(self) -> None:
        for alan in (
            "maks_hiz_mps",
            "maks_dikey_hiz_mps",
            "maks_ivme_mps2",
            "maks_jerk_mps3",
            "maks_yanal_ivme_mps2",
        ):
            deger = getattr(self, alan)
            if isinstance(deger, (bool, np.bool_)) or not np.isscalar(deger):
                raise ValueError(f"{alan} pozitif ve sonlu bir sayı olmalıdır.")
            if not np.isfinite(deger) or float(deger) <= 0.0:
                raise ValueError(f"{alan} pozitif ve sonlu bir sayı olmalıdır.")


@dataclass(frozen=True)
class ZamanliRota:
    """Zaman parametrelenmiş rota ve örneklenmiş kinematik büyüklükleri."""

    noktalar_m: np.ndarray
    yay_uzunlugu_m: np.ndarray
    zaman_s: np.ndarray
    hiz_mps: np.ndarray
    hiz_vektoru_mps: np.ndarray
    ivme_vektoru_mps2: np.ndarray
    jerk_vektoru_mps3: np.ndarray
    egrilik_1pm: np.ndarray
    metrikler: dict[str, float]

    @property
    def sure_s(self) -> float:
        return float(self.zaman_s[-1])

    @property
    def uygulanabilir(self) -> bool:
        return bool(self.metrikler["limitler_saglandi"] >= 1.0)


def _sonlu_3b_dizi(noktalar: Any) -> np.ndarray:
    p = np.asarray(noktalar, dtype=float)
    if p.ndim != 2 or p.shape[1] != 3:
        raise ValueError("noktalar (N, 3) biçiminde bir dizi olmalıdır.")
    if not np.all(np.isfinite(p)):
        raise ValueError("rota noktaları yalnızca sonlu sayılar içermelidir.")
    return p


def _vektor_normu(a: np.ndarray) -> np.ndarray:
    return np.linalg.norm(a, axis=1)


def zaman_parametrele(
    noktalar_m: Any,
    sinirlar: KinematikSinirlar | None = None,
    *,
    tekrar_toleransi_m: float = 1e-9,
) -> ZamanliRota:
    """3B poligonal rotaya hız/ivme/jerk limitli bir zaman profili atar.

    Hız profili; toplam hız, dikey hız ve eğrilikten türetilen yanal ivme
    limitleriyle sınırlandırılır. İleri/geri geçişler teğetsel ivme limitini
    uygular. Son olarak örneklenmiş ivme ve jerk taşmaları tek bir zaman
    ölçekleme katsayısıyla giderilir.

    Başlangıç ve bitiş hızları sıfırdır. Ardışık yinelenen noktalar atılır.
    En az üç farklı nokta gereklidir. Bu yöntem araç kütlesi, itki, aerodinamik,
    motor tepkisi, rüzgâr veya yönelim dinamiklerini modellemez.
    """
    limit = sinirlar or KinematikSinirlar()
    if not isinstance(limit, KinematikSinirlar):
        raise TypeError("sinirlar KinematikSinirlar türünde olmalıdır.")
    if (
        isinstance(tekrar_toleransi_m, (bool, np.bool_))
        or not np.isscalar(tekrar_toleransi_m)
        or not np.isfinite(tekrar_toleransi_m)
        or float(tekrar_toleransi_m) < 0.0
    ):
        raise ValueError("tekrar_toleransi_m negatif olmayan sonlu bir sayı olmalıdır.")

    p0 = _sonlu_3b_dizi(noktalar_m)
    if len(p0) < 3:
        raise ValueError("zaman parametreleme için en az üç rota noktası gereklidir.")

    # Yalnızca ardışık tekrarları kaldır; başlangıç ve bitiş sıralaması korunur.
    p = [p0[0]]
    for nokta in p0[1:]:
        if float(np.linalg.norm(nokta - p[-1])) > float(tekrar_toleransi_m):
            p.append(nokta)
    p = np.asarray(p, dtype=float)
    if len(p) < 3:
        raise ValueError("yinelenen noktalar çıkarıldıktan sonra en az üç farklı nokta kalmalıdır.")

    ds = np.linalg.norm(np.diff(p, axis=0), axis=1)
    if np.any(ds <= 0.0) or not np.all(np.isfinite(ds)):
        raise ValueError("rota yay uzunluğu artan ve sonlu olmalıdır.")
    s = np.concatenate(([0.0], np.cumsum(ds)))

    # Yay uzunluğuna göre birim teğet ve eğrilik yaklaşıklandırması.
    dp_ds = np.gradient(p, s, axis=0, edge_order=2)
    tangent_norm = _vektor_normu(dp_ds)
    if np.any(tangent_norm <= 1e-10):
        raise ValueError("rotada tanımsız teğet (geri dönüş/keskin cusp) bulundu.")
    tangent = dp_ds / tangent_norm[:, None]
    curvature = _vektor_normu(np.gradient(tangent, s, axis=0, edge_order=2))
    curvature = np.nan_to_num(curvature, nan=0.0, posinf=0.0, neginf=0.0)

    # Yerel hız üst sınırları.
    speed_cap = np.full(len(p), float(limit.maks_hiz_mps))
    vertical_component = np.abs(tangent[:, 2])
    vertical_mask = vertical_component > 1e-12
    speed_cap[vertical_mask] = np.minimum(
        speed_cap[vertical_mask],
        float(limit.maks_dikey_hiz_mps) / vertical_component[vertical_mask],
    )
    curve_mask = curvature > 1e-12
    speed_cap[curve_mask] = np.minimum(
        speed_cap[curve_mask],
        np.sqrt(float(limit.maks_yanal_ivme_mps2) / curvature[curve_mask]),
    )

    # Teğetsel ivme için ileri ve geri erişilebilirlik geçişleri.
    speed = speed_cap.copy()
    speed[0] = 0.0
    speed[-1] = 0.0
    for i in range(1, len(speed)):
        reachable = np.sqrt(speed[i - 1] ** 2 + 2.0 * float(limit.maks_ivme_mps2) * ds[i - 1])
        speed[i] = min(speed[i], reachable)
    for i in range(len(speed) - 2, -1, -1):
        reachable = np.sqrt(speed[i + 1] ** 2 + 2.0 * float(limit.maks_ivme_mps2) * ds[i])
        speed[i] = min(speed[i], reachable)

    segment_speed_sum = speed[:-1] + speed[1:]
    if np.any(segment_speed_sum <= 1e-12):
        raise ValueError("başlangıç/bitiş arasında uygulanabilir bir hız profili oluşturulamadı.")
    dt = 2.0 * ds / segment_speed_sum
    if not np.all(np.isfinite(dt)) or np.any(dt <= 0.0):
        raise RuntimeError("zaman profili sonlu ve pozitif segment süreleri üretemedi.")
    time_s = np.concatenate(([0.0], np.cumsum(dt)))

    # Örneklenmiş fiziksel türevleri hesapla; taşma varsa zamanı ölçekle.
    velocity = tangent * speed[:, None]

    def derivatives(t: np.ndarray, v: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        acceleration = np.gradient(v, t, axis=0, edge_order=2)
        jerk = np.gradient(acceleration, t, axis=0, edge_order=2)
        return acceleration, jerk

    acceleration, jerk = derivatives(time_s, velocity)
    lateral_acc = curvature * speed**2
    max_speed = float(np.max(_vektor_normu(velocity)))
    max_vertical_speed = float(np.max(np.abs(velocity[:, 2])))
    max_acc = float(np.max(_vektor_normu(acceleration)))
    max_jerk = float(np.max(_vektor_normu(jerk)))
    max_lateral = float(np.max(lateral_acc))

    factor = max(
        1.0,
        max_speed / float(limit.maks_hiz_mps),
        max_vertical_speed / float(limit.maks_dikey_hiz_mps),
        np.sqrt(max_acc / float(limit.maks_ivme_mps2)),
        np.cbrt(max_jerk / float(limit.maks_jerk_mps3)),
        np.sqrt(max_lateral / float(limit.maks_yanal_ivme_mps2)),
    )
    if factor > 1.0:
        factor *= 1.0 + 1e-9
        time_s = time_s * factor
        velocity = velocity / factor
        speed = speed / factor
        acceleration, jerk = derivatives(time_s, velocity)
        lateral_acc = curvature * speed**2

    max_speed = float(np.max(_vektor_normu(velocity)))
    max_vertical_speed = float(np.max(np.abs(velocity[:, 2])))
    max_acc = float(np.max(_vektor_normu(acceleration)))
    max_jerk = float(np.max(_vektor_normu(jerk)))
    max_lateral = float(np.max(lateral_acc))
    eps = 1e-7
    metrikler = {
        "maks_hiz_mps": max_speed,
        "maks_dikey_hiz_mps": max_vertical_speed,
        "maks_ivme_mps2": max_acc,
        "maks_jerk_mps3": max_jerk,
        "maks_yanal_ivme_mps2": max_lateral,
        "zaman_olcekleme_katsayisi": float(factor),
        "limitler_saglandi": float(
            max_speed <= limit.maks_hiz_mps + eps
            and max_vertical_speed <= limit.maks_dikey_hiz_mps + eps
            and max_acc <= limit.maks_ivme_mps2 + eps
            and max_jerk <= limit.maks_jerk_mps3 + eps
            and max_lateral <= limit.maks_yanal_ivme_mps2 + eps
        ),
    }
    if not metrikler["limitler_saglandi"]:
        raise RuntimeError("zaman ölçekleme sonrasında en az bir kinematik limit aşıldı.")

    return ZamanliRota(
        noktalar_m=p.copy(),
        yay_uzunlugu_m=s,
        zaman_s=time_s,
        hiz_mps=speed,
        hiz_vektoru_mps=velocity,
        ivme_vektoru_mps2=acceleration,
        jerk_vektoru_mps3=jerk,
        egrilik_1pm=curvature,
        metrikler=metrikler,
    )
