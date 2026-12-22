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
from experiments.ruzgar_deneyi import ruzgarli_degerlendir


class TestEdgeCases(unittest.TestCase):
    def test_lbfgsb_iterasyon_butcesi_pozitif_tam_sayi_olmali(self):
        ctrl = np.zeros((6, 3), dtype=float)
        gecersiz_degerler = (0, -1, 1.5, True, np.bool_(True), "10", None)
        for maxiter in gecersiz_degerler:
            with self.subTest(maxiter=maxiter):
                with patch.object(planner, "minimize") as minimize:
                    with self.assertRaisesRegex(ValueError, "pozitif bir tam sayı"):
                        planner.gradyan_bspline_optimize_et(
                            ctrl, yontem="lbfgs", maxiter_lbfgs=maxiter
                        )
                    minimize.assert_not_called()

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

    def test_safety_gate_accounts_for_bounded_geometry_uncertainty(self):
        obstacle = (25.0, 25.0, 10.0, 42.0)
        route = np.array([[5.0, 39.0, 10.0], [45.0, 39.0, 10.0]])
        with patch.object(planner, "ENGELLER", [obstacle]):
            accepted = planner.guvenlik_kabul_kontrolu(
                route,
                bspline=False,
                guvenlik_payi=3.0,
                n_yogun=2,
                adaptif_alt_bolum=0,
                belirsizlik_payi_m=0.5,
            )
            rejected = planner.guvenlik_kabul_kontrolu(
                route,
                bspline=False,
                guvenlik_payi=3.0,
                n_yogun=2,
                adaptif_alt_bolum=0,
                belirsizlik_payi_m=1.1,
            )
        self.assertTrue(accepted["kabul_edildi"])
        self.assertAlmostEqual(
            accepted["belirsizlik_duzeltilmis_min_aciklik_m"], 3.5, places=3
        )
        self.assertFalse(rejected["kabul_edildi"])
        self.assertLess(
            rejected["belirsizlik_duzeltilmis_min_aciklik_m"], 3.0
        )
        self.assertEqual(
            rejected["surekli_dogrulama"]["status"],
            "collision_or_margin_violation",
        )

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

    def test_karsi_ruzgarli_analitik_gradyan_sonlu_farkla_uyumludur(self):
        x, M = self._ornek_x()
        kw = dict(ruzgar=[-9.9, 0.0, 0.0], ruzgar_kesme=0.0)
        _, g = planner.amac_ve_analitik_gradyan(x, *M, **kw)
        for i in (0, 7, 20, 41, 53):
            e = np.zeros_like(x)
            e[i] = 1e-6
            fd = (planner.amac_ve_analitik_gradyan(x + e, *M, **kw)[0]
                  - planner.amac_ve_analitik_gradyan(x - e, *M, **kw)[0]) / 2e-6
            self.assertAlmostEqual(g[i], fd, delta=1e-4 * (1.0 + abs(fd)))

    def test_karsi_ruzgar_kesme_gradyani_sonlu_farkla_uyumludur(self):
        x, M = self._ornek_x()
        kw = dict(ruzgar=[-2.0, 0.0, 0.0], ruzgar_kesme=0.3)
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

    def test_ruzgarsiz_degerlendirme_suresi_uzunluk_boluhiz_ile_tutarlidir(self):
        Q = np.array([
            [5.0, 5.0, 10.0],
            [25.0, 5.0, 10.0],
            [45.0, 5.0, 10.0],
            [65.0, 5.0, 10.0],
            [95.0, 5.0, 10.0],
        ])
        result = ruzgarli_degerlendir(Q, [0.0, 0.0, 0.0], n=512)
        self.assertAlmostEqual(result["sure_s"], result["uzunluk_m"] / 10.0, places=9)

    def test_sifir_uzunluklu_spline_araliklari_sifir_sure_olarak_islenir(self):
        Q = np.array([
            [5.0, 5.0, 10.0],
            [5.0, 5.0, 10.0],
            [5.0, 5.0, 10.0],
            [5.0, 5.0, 10.0],
            [95.0, 5.0, 10.0],
        ])
        result = ruzgarli_degerlendir(Q, [0.0, 0.0, 0.0], n=512)
        self.assertTrue(np.isfinite(result["sure_s"]))
        self.assertAlmostEqual(result["sure_s"], result["uzunluk_m"] / 10.0, places=9)

    def test_kuyruk_ruzgari_yuksek_hizda_sayisal_olarak_stabildir(self):
        Q = np.array([
            [5.0, 5.0, 10.0],
            [25.0, 5.0, 10.0],
            [45.0, 5.0, 10.0],
            [65.0, 5.0, 10.0],
            [95.0, 5.0, 10.0],
        ])
        result = ruzgarli_degerlendir(Q, [9.999, 0.0, 0.0], n=512)
        self.assertTrue(np.isfinite(result["sure_s"]))
        self.assertGreater(result["sure_s"], 0.0)
        self.assertAlmostEqual(result["sure_s"], 90.0 / 19.999, places=7)

    def test_karsi_ruzgar_hava_hizina_yakinken_sayisal_olarak_stabildir(self):
        Q = np.array([
            [5.0, 5.0, 10.0],
            [25.0, 5.0, 10.0],
            [45.0, 5.0, 10.0],
            [65.0, 5.0, 10.0],
            [95.0, 5.0, 10.0],
        ])
        wind_speed = 9.99999999999
        result = ruzgarli_degerlendir(Q, [-wind_speed, 0.0, 0.0], n=512)
        expected = result["uzunluk_m"] / (10.0 - wind_speed)
        self.assertTrue(np.isfinite(result["sure_s"]))
        self.assertGreater(result["sure_s"], 0.0)
        self.assertTrue(np.isclose(result["sure_s"], expected, rtol=1e-10, atol=0.0))

    def test_sifir_uzunluklu_aralik_karsi_ruzgar_modelinde_sifir_sure_alir(self):
        Q = np.array([
            [5.0, 5.0, 10.0],
            [5.0, 5.0, 10.0],
            [5.0, 5.0, 10.0],
            [5.0, 5.0, 10.0],
            [95.0, 5.0, 10.0],
        ])
        result = ruzgarli_degerlendir(Q, [-2.0, 0.0, 0.0], n=512)
        self.assertTrue(np.isfinite(result["sure_s"]))
        self.assertAlmostEqual(result["sure_s"], result["uzunluk_m"] / 8.0, places=9)

    def test_ruzgarlı_degerlendir_gecersiz_ruzgar_girdilerini_reddeder(self):
        Q = np.array([[5.0, 5.0, 10.0], [25.0, 5.0, 10.0], [45.0, 5.0, 10.0], [65.0, 5.0, 10.0]])
        for wind, alpha in (([10.0, 0.0, 0.0], 0.0), ([np.nan, 0.0, 0.0], 0.0), ([1.0, 2.0], 0.0), ([1.0, 0.0, 0.0], np.nan)):
            with self.subTest(wind=wind, alpha=alpha):
                with self.assertRaises(ValueError):
                    ruzgarli_degerlendir(Q, wind, alfa=alpha, n=128)

    def test_ruzgar_objektifi_gecersiz_referans_yuksekligini_reddeder(self):
        x, M = self._ornek_x()
        with self.assertRaises(ValueError):
            planner.amac_ve_analitik_gradyan(
                x, *M, ruzgar=[2.0, 1.0, 0.0], ruzgar_kesme=0.3, ruzgar_z_ref=0.0
            )


if __name__ == "__main__":
    unittest.main()
