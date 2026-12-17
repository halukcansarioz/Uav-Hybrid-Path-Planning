"""Tüm deneyleri çalıştırır ve sonuçları results/ klasörüne kaydeder."""
# GÖREV: Tek komutla ana deneyi çalıştırır; sonuç dosyalarını ve grafikleri results/ içine yazar.
import os
import sys

# Ana modülün bulunduğu klasörü bul ve Python yoluna ekle
_HERE = os.path.dirname(os.path.abspath(__file__))
_CANDIDATES = [_HERE, os.path.dirname(_HERE)]
ROOT = next(
    (c for c in _CANDIDATES if os.path.isfile(os.path.join(c, "iha_hibrit_rota_planlama.py")) or os.path.isdir(os.path.join(c, "src"))),
    None,
)
if ROOT is None:
    raise FileNotFoundError("iha_hibrit_rota_planlama.py veya src/ dizini beklenen konumlarda bulunamadı.")
for _p in (ROOT, os.path.join(ROOT, "src")):
    if os.path.isdir(_p) and _p not in sys.path:
        sys.path.insert(0, _p)

import iha_hibrit_rota_planlama as sim

# Deneyi başlat
if __name__ == "__main__":
    res = sim.tum_sonuclari_ve_grafikleri_uret(os.path.join(ROOT, "results"))
    print("Simülasyon ve grafikler güncellendi:", res)
