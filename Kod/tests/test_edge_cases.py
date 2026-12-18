import sys
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import iha_hibrit_rota_planlama as planner
from enerji_modeli import EnerjiParametreleri, bspline_enerjisi, cokgen_enerjisi


class TestEdgeCases(unittest.TestCase):
    def test_enerji_duz_segment_tirmanis_sifir(self):
        waypoints = np.array([[0.0, 0.0, 10.0], [50.0, 0.0, 10.0]])
        sonuc = cokgen_enerjisi(waypoints)
        self.assertAlmostEqual(sonuc["e_tirmanis_J"], 0.0, places=6)
        self.assertAlmostEqual(sonuc["uzunluk_m"], 50.0, places=3)

    def test_enerji_inis_rejenerasyon_yok(self):
        waypoints = np.array([[0.0, 0.0, 30.0], [50.0, 0.0, 10.0]])
        sonuc = cokgen_enerjisi(waypoints)
        self.assertAlmostEqual(sonuc["e_tirmanis_J"], 0.0, places=6)

    def test_enerji_kose_payi_kuculdukce_artar(self):
        keskin_rota = np.array([
            [0.0, 0.0, 10.0],
            [20.0, 0.0, 10.0],
            [20.0, 20.0, 10.0],
        ])
        genis_pay = cokgen_enerjisi(keskin_rota, EnerjiParametreleri(kose_payi=1.0))
        dar_pay = cokgen_enerjisi(keskin_rota, EnerjiParametreleri(kose_payi=0.1))
        self.assertGreater(dar_pay["enerji_J"], genis_pay["enerji_J"])
        self.assertGreater(dar_pay["sure_s"], genis_pay["sure_s"])

    def test_guvenlik_kapisi_bos_engel_listesi(self):
        rota = np.array([[5.0, 5.0, 8.0], [95.0, 95.0, 32.0]])
        with patch.object(planner, "ENGELLER", []):
            sonuc = planner.guvenlik_kabul_kontrolu(rota, bspline=False)
        self.assertIsNone(sonuc["min_aciklik_m"])
        self.assertTrue(sonuc["carpisma_yok"])
        self.assertTrue(sonuc["kabul_edildi"])

    def test_guvenlik_kapisi_ozel_esik_reddi(self):
        engel = planner.ENGELLER[0]  # (25.0, 25.0, 10.0, 42.0)
        cx, cy, r, h = engel
        z_test = min(10.0, h)
        # Engele tam 4.0 m yatay mesafede düz segment (3.0 m kabul, 5.0 m ret)
        y_hat = cy + r + 4.0
        rota = np.array([[cx - 20.0, y_hat, z_test], [cx + 20.0, y_hat, z_test]])
        with patch.object(planner, "ENGELLER", [engel]):
            sonuc_3m = planner.guvenlik_kabul_kontrolu(
                rota, bspline=False, guvenlik_payi=3.0
            )
            sonuc_5m = planner.guvenlik_kabul_kontrolu(
                rota, bspline=False, guvenlik_payi=5.0
            )
        self.assertAlmostEqual(sonuc_3m["min_aciklik_m"], 4.0, places=3)
        self.assertTrue(sonuc_3m["kabul_edildi"])
        self.assertFalse(sonuc_5m["kabul_edildi"])

    def test_safety_gate_rejects_collision_between_sparse_samples(self):
        # The only two dense samples are clear, but the segment crosses the cylinder.
        obstacle = (5.0, 0.0, 1.0, 10.0)
        route = np.array([[0.0, 0.0, 5.0], [10.0, 0.0, 5.0]])
        with patch.object(planner, "ENGELLER", [obstacle]):
            result = planner.guvenlik_kabul_kontrolu(
                route,
                bspline=False,
                guvenlik_payi=0.5,
                n_yogun=2,
                adaptif_alt_bolum=0,
            )
        self.assertFalse(result["kabul_edildi"])
        self.assertFalse(result["surekli_guvenlik_saglandi"])
        self.assertEqual(
            result["surekli_dogrulama"]["status"],
            "collision_or_margin_violation",
        )
        self.assertEqual(result["degerlendirilen_nokta"], 2)

    def test_bspline_enerji_pozitif_ve_sonlu(self):
        t = np.linspace(0.0, 1.0, 20)
        Q = np.column_stack([5.0 + 90.0 * t, 5.0 + 90.0 * t, 8.0 + 24.0 * t])
        sonuc = bspline_enerjisi(Q)
        self.assertGreater(sonuc["enerji_J"], 0.0)
        self.assertTrue(np.isfinite(sonuc["enerji_J"]))

    def _ornek_x(self):
        B, d1, d2, d3 = planner.bspline_matrisleri_olustur(20)
        t = np.linspace(0.0, 1.0, 20)
        Q = np.column_stack([5.0 + 90.0 * t, 5.0 + 90.0 * t + 6.0 * np.sin(np.pi * t), 8.0 + 24.0 * t])
        return Q[1:-1].flatten(), (B, d1, d2, d3)

    def test_ruzgar_sifir_iken_rüzgarsiz_amaçla_ayni(self):
        x, M = self._ornek_x()
        f0, g0 = planner.amac_ve_analitik_gradyan(x, *M)
        f1, g1 = planner.amac_ve_analitik_gradyan(x, *M, ruzgar=[0.0, 0.0, 0.0], ruzgar_kesme=0.3)
        self.assertAlmostEqual(f0, f1, places=8)
        self.assertLess(float(np.abs(g0 - g1).max()), 1e-9)

    def test_ruzgarli_analitik_gradyan_sonlu_farkla_uyumlu(self):
        x, M = self._ornek_x()
        kw = dict(ruzgar=[3.0, -2.5, 0.0], ruzgar_kesme=0.3)
        _, g = planner.amac_ve_analitik_gradyan(x, *M, **kw)
        for i in (0, 7, 20, 41, 53):
            e = np.zeros_like(x)
            e[i] = 1e-6
            fd = (planner.amac_ve_analitik_gradyan(x + e, *M, **kw)[0]
                  - planner.amac_ve_analitik_gradyan(x - e, *M, **kw)[0]) / 2e-6
            self.assertAlmostEqual(g[i], fd, delta=1e-4 * (1.0 + abs(fd)))

    def test_ruzgar_hizi_hava_hizindan_buyukse_hata(self):
        x, M = self._ornek_x()
        with self.assertRaises(ValueError):
            planner.amac_ve_analitik_gradyan(x, *M, ruzgar=[12.0, 0.0, 0.0], ucus_hizi=10.0)


if __name__ == "__main__":
    unittest.main()
