"""Canlı hava durumu ve iterasyonlu değerlendirme yardımcıları için çevrimdışı birim testleri."""
import sys
import unittest
from pathlib import Path

import numpy as np

KOD_DIZINI = Path(__file__).resolve().parents[1]
if str(KOD_DIZINI) not in sys.path:
    sys.path.insert(0, str(KOD_DIZINI))

from experiments import canli_hava_ve_iterasyon as ch


class TestCanliHavaVeIterasyon(unittest.TestCase):
    def test_hava_yogunlugu_isa(self):
        rho = ch.hava_yogunlugu_hesapla(15.0, 1013.25)
        self.assertAlmostEqual(rho, 1.225, places=3)

    def test_hava_yogunlugu_gecersiz_girdi(self):
        with self.assertRaises(ValueError):
            ch.hava_yogunlugu_hesapla(-300.0, 1013.25)
        with self.assertRaises(ValueError):
            ch.hava_yogunlugu_hesapla(15.0, 0.0)

    def test_ruzgar_vektoru_kuzeyden_esme(self):
        w = ch.ruzgar_vektoru_hesapla(5.0, 0.0)
        self.assertAlmostEqual(w[0], 0.0, places=6)
        self.assertAlmostEqual(w[1], -5.0, places=6)

    def test_karsi_ruzgar_sureyi_uzatir_kuyruk_kisaltir(self):
        Q = np.linspace([0.0, 0.0, 10.0], [100.0, 0.0, 10.0], 10)
        karsi = ch.ruzgar_etkili_rota_degerlendir(Q, ruzgar_hizi_ms=3.0, ruzgar_yonu_derece=90.0)
        kuyruk = ch.ruzgar_etkili_rota_degerlendir(Q, ruzgar_hizi_ms=3.0, ruzgar_yonu_derece=270.0)
        self.assertGreater(karsi["sure_ruzgarli_s"], kuyruk["sure_ruzgarli_s"])
        self.assertGreater(karsi["enerji_ruzgarli_j"], kuyruk["enerji_ruzgarli_j"])

    def test_cevrimdisi_iterasyonlu_deney_calisir(self):
        hava = ch.varsayilan_cevrimdisi_hava()
        sonuc = ch.iterasyonlu_hibrit_deney_calistir(
            hava=hava,
            seed=42,
            lbfgs_adimlari=(0, 20),
            pso_parcacik=12,
            pso_iter=15,
        )
        self.assertEqual(len(sonuc["iterasyon_gecmisi"]), 2)
        self.assertLessEqual(
            sonuc["iterasyon_gecmisi"][1]["maliyet"],
            sonuc["iterasyon_gecmisi"][0]["maliyet"],
        )


if __name__ == "__main__":
    unittest.main()
