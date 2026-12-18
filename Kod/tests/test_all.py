"""İHA Hibrit 3B Rota Planlama, Analitik Gradyan, Güvenlik Sınırı ve Çoklu Çözücü Testleri."""
# GÖREV: Projenin birim testleri. Her test, kodun bir parçasının doğru çalıştığını kontrol eder.
import csv
import json
import os
import sys
import unittest
from unittest.mock import patch
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for _p in (ROOT, os.path.join(ROOT, "src")):
    if os.path.isdir(_p) and _p not in sys.path:
        sys.path.insert(0, _p)

import iha_hibrit_rota_planlama as sim


class TestHybridUAVPlanner(unittest.TestCase):
    @classmethod
    # TEST: Testlerden önce: sonuç dosyaları yoksa bir kez üret
    def setUpClass(cls):
        res_dir = os.path.join(ROOT, "results")
        required = [
            os.path.join(res_dir, "sim_results.json"),
            os.path.join(res_dir, "all_optimizers_summary.json"),
            os.path.join(res_dir, "figures", "fig1_3d_trajectories.png"),
            os.path.join(res_dir, "figures", "fig2_top_and_altitude.png"),
            os.path.join(res_dir, "figures", "fig3_curvature_and_smoothness.png"),
            os.path.join(res_dir, "figures", "fig4_convergence_and_metrics.png"),
        ]
        if not all(os.path.isfile(p) for p in required):
            sim.tum_sonuclari_ve_grafikleri_uret(res_dir)

    # TEST: Eğri tam kalkışta başlayıp tam hedefte bitiyor mu?
    def test_bspline_endpoints_preserved(self):
        ctrl = np.linspace(sim.BASLANGIC, sim.HEDEF, 20)
        B0, _, _, _ = sim.bspline_matrisleri_olustur(20, 3, 150)
        P = B0 @ ctrl
        self.assertEqual(P.shape, (150, 3))
        self.assertTrue(np.allclose(P[0], sim.BASLANGIC, atol=1e-6))
        self.assertTrue(np.allclose(P[-1], sim.HEDEF, atol=1e-6))

    # TEST: Elle türetilen gradyan formülü doğru mu? (sayısal türevle karşılaştırılır)
    def test_analytical_gradient_matches_finite_difference(self):
        np.random.seed(42)
        B, d1B, d2B, d3B = sim.bspline_matrisleri_olustur(20, 3, 150)
        candidates = [
            np.linspace(sim.BASLANGIC, sim.HEDEF, 20)[1:-1].flatten() + np.random.randn(54) * 0.5,
            np.linspace(sim.BASLANGIC, sim.HEDEF, 20)[1:-1].flatten() + np.random.randn(54) * 4.0,
            np.tile([25.0, 25.0, 20.0], 18) + np.random.randn(54) * 0.2,      # Derin engel ihlali (sigmoid ~ 1)
            np.tile([-150.0, -150.0, 20.0], 18) + np.random.randn(54) * 0.5,  # Engelden tamamen uzak (sigmoid ~ 0)
            np.linspace(sim.BASLANGIC, sim.BASLANGIC + 0.05, 20)[1:-1].flatten(),  # Düşük hız rejimi (V -> 0)
        ]
        for x in candidates:
            _, g_ana = sim.amac_ve_analitik_gradyan(x, B, d1B, d2B, d3B, engel_agirlik=28.0)

            eps = 1e-6
            g_num = np.zeros_like(x)
            for i in range(len(x)):
                xp = x.copy(); xp[i] += eps
                xm = x.copy(); xm[i] -= eps
                fp, _ = sim.amac_ve_analitik_gradyan(xp, B, d1B, d2B, d3B, engel_agirlik=28.0)
                fm, _ = sim.amac_ve_analitik_gradyan(xm, B, d1B, d2B, d3B, engel_agirlik=28.0)
                g_num[i] = (fp - fm) / (2 * eps)

            rel_err = np.linalg.norm(g_ana - g_num) / (np.linalg.norm(g_num) + 1e-12)
            self.assertLess(rel_err, 1e-6)

    # TEST: Dört çözücünün her biri PSO taslağını beklendiği gibi yumuşatıyor mu?
    def test_all_gradient_optimizers_improve_pso_draft(self):
        np.random.seed(42)
        wps, _, _ = sim.pso_calistir(n_wp=6, n_parcacik=60, n_iter=120)
        ctrl = sim.cokgen_ornekle(wps, n_ornek=20)
        m_raw = sim.metrik_hesapla(sim.cokgen_ornekle(wps, n_ornek=150), ham_waypointler=wps)

        for opt in ("lbfgs", "armijo_gd", "nesterov", "adam"):
            Q_h, P_h, V_h, A_h, J_h, _, _ = sim.gradyan_bspline_optimize_et(ctrl, engel_agirlik=28.0, yontem=opt)
            m = sim.metrik_hesapla(P_h, V_h, A_h, J_h)
            gate = sim.guvenlik_kabul_kontrolu(Q_h, bspline=True)
            self.assertGreater(m["min_aciklik_m"], 0.0, f"{opt} collided")
            self.assertLess(m["maks_donus_deg"], m_raw["maks_donus_deg"], f"{opt} did not smooth turns")
            if opt in ("lbfgs", "adam"):
                self.assertTrue(gate["kabul_edildi"], f"{opt} should pass 3 m gate")
            else:
                self.assertFalse(gate["kabul_edildi"], f"{opt} expected below 3 m gate")

    # TEST: GA engellerin içinden geçmeyen bir taslak üretiyor mu?
    def test_ga_global_planner_produces_safe_draft(self):
        np.random.seed(42)
        wps_ga, _, _ = sim.ga_calistir(n_wp=6, n_birey=30, n_nesil=40)
        m_ga = sim.metrik_hesapla(sim.cokgen_ornekle(wps_ga, n_ornek=150), ham_waypointler=wps_ga)
        self.assertGreater(m_ga["min_aciklik_m"], 0.0)

    # TEST: Hibrit rota 3 m güvenlik şartını sağlıyor mu?
    def test_hybrid_meets_minimum_safety_clearance_3m(self):
        np.random.seed(42)
        wps, _, _ = sim.pso_calistir(n_wp=6, n_parcacik=60, n_iter=120)
        ctrl = sim.cokgen_ornekle(wps, n_ornek=20)
        Q_h, P_h, _, _, _, _, _ = sim.gradyan_bspline_optimize_et(ctrl, engel_agirlik=28.0, yontem="lbfgs")
        raw_150 = float(np.min(sim.engel_mesafesi_3b(P_h)))
        B_10k, _, _, _ = sim.bspline_matrisleri_olustur(len(Q_h), derece=3, n_ornek=10000)
        raw_10k = float(np.min(sim.engel_mesafesi_3b(B_10k @ Q_h)))
        self.assertGreaterEqual(raw_150, sim.GUVENLIK_PAYI, f"150 nokta ham açıklık < 3.0 m: {raw_150:.4f}")
        self.assertGreaterEqual(raw_10k, sim.GUVENLIK_PAYI, f"10.000 nokta ham açıklık < 3.0 m: {raw_10k:.4f}")

    # TEST: Dönüş açısı gerçek köşelerden mi ölçülüyor?
    def test_pso_true_waypoint_turn_angle_computed_from_raw_waypoints(self):
        np.random.seed(42)
        wps, _, _ = sim.pso_calistir(n_wp=6, n_parcacik=60, n_iter=120)
        P_150 = sim.cokgen_ornekle(wps, n_ornek=150)
        m_wp = sim.metrik_hesapla(P_150, ham_waypointler=wps)
        m_diluted = sim.metrik_hesapla(P_150)
        self.assertGreater(m_wp["maks_donus_deg"], m_diluted["maks_donus_deg"])
        self.assertGreater(m_wp["maks_donus_deg"], 35.0)

    # TEST: Elle yazılan L-BFGS maliyeti düşürüyor ve sınırları aşmıyor mu?
    def test_lbfgs_b_sifirdan_reduces_cost_and_respects_bounds(self):
        np.random.seed(42)
        wps, _, _ = sim.pso_calistir(n_wp=6, n_parcacik=30, n_iter=40)
        ctrl = sim.cokgen_ornekle(wps, n_ornek=20)
        B, d1B, d2B, d3B = sim.bspline_matrisleri_olustur(20, 3, 150)
        x0 = ctrl[1:-1].flatten()
        lb = np.tile([2.0, 2.0, sim.Z_MIN], 18)
        ub = np.tile([98.0, 98.0, sim.Z_MAX], 18)
        fn = lambda x: sim.amac_ve_analitik_gradyan(x, B, d1B, d2B, d3B, engel_agirlik=28.0)
        x_opt, hist = sim.lbfgs_b_sifirdan(fn, x0, lb, ub, maxiter=60)
        self.assertLess(hist[-1], hist[0])
        self.assertTrue(np.all(x_opt >= lb - 1e-9))
        self.assertTrue(np.all(x_opt <= ub + 1e-9))

    # TEST: Aynı seed aynı sonucu veriyor mu?
    def test_deterministic_reproducibility_with_seed(self):
        np.random.seed(42)
        w1, _, _ = sim.pso_calistir(n_wp=6, n_parcacik=25, n_iter=30)
        np.random.seed(42)
        w2, _, _ = sim.pso_calistir(n_wp=6, n_parcacik=25, n_iter=30)
        self.assertTrue(np.allclose(w1, w2, atol=1e-12))

    # TEST: İrtifa 3-48 m arasında kalıyor mu?
    def test_altitude_stays_within_box_bounds(self):
        np.random.seed(42)
        wps, _, _ = sim.pso_calistir(n_wp=6, n_parcacik=30, n_iter=40)
        ctrl = sim.cokgen_ornekle(wps, n_ornek=20)
        Q_opt, P_h, _, _, _, _, _ = sim.gradyan_bspline_optimize_et(ctrl, engel_agirlik=28.0, yontem="lbfgs")
        self.assertTrue(np.all(Q_opt[:, 2] >= sim.Z_MIN - 1e-6))
        self.assertTrue(np.all(Q_opt[:, 2] <= sim.Z_MAX + 1e-6))
        self.assertTrue(np.all(P_h[:, 2] >= sim.Z_MIN - 1e-3))
        self.assertTrue(np.all(P_h[:, 2] <= sim.Z_MAX + 1e-3))

    # TEST: Eğri C2 sürekli mi, türev matrisleri doğru mu?
    def test_bspline_c2_continuity_smoothness(self):
        np.random.seed(42)
        ctrl = np.linspace(sim.BASLANGIC, sim.HEDEF, 20)
        ctrl[1:-1, 0] += 8.0 * np.sin(np.linspace(0, np.pi, 18))
        _, _, d2B_150, _ = sim.bspline_matrisleri_olustur(20, 3, 150)
        _, _, d2B_300, _ = sim.bspline_matrisleri_olustur(20, 3, 300)
        A150 = d2B_150 @ ctrl
        A300 = d2B_300 @ ctrl
        self.assertTrue(np.all(np.isfinite(A150)))
        j150 = float(np.max(np.abs(np.diff(A150[20:-20], axis=0))))
        j300 = float(np.max(np.abs(np.diff(A300[40:-40], axis=0))))
        self.assertLess(j300, j150 * 0.65)
        B_d, d1B_d, d2B_d, _ = sim.bspline_matrisleri_olustur(20, 3, 400)
        P_d = B_d @ ctrl
        V_d = d1B_d @ ctrl
        A_d = d2B_d @ ctrl
        du = 1.0 / (400 - 1)
        V_num = (P_d[2:] - P_d[:-2]) / (2.0 * du)
        A_num = (V_d[2:] - V_d[:-2]) / (2.0 * du)
        self.assertLess(np.linalg.norm(V_d[1:-1] - V_num) / np.linalg.norm(V_d[1:-1]), 1e-3)
        self.assertLess(np.linalg.norm(A_d[1:-1] - A_num) / np.linalg.norm(A_d[1:-1]), 2e-2)

    # TEST: Sonuç dosyaları ve grafikler var mı, birbiriyle tutarlı mı?
    def test_results_artifacts_exist_and_consistent(self):
        res_dir = os.path.join(ROOT, "results")
        sim_path = os.path.join(res_dir, "sim_results.json")
        all_path = os.path.join(res_dir, "all_optimizers_summary.json")
        self.assertTrue(os.path.isfile(sim_path))
        self.assertTrue(os.path.isfile(all_path))
        with open(sim_path, encoding="utf-8") as f:
            sim_data = json.load(f)
        with open(all_path, encoding="utf-8") as f:
            all_data = json.load(f)
        self.assertEqual(sim_data["hybrid_pso_grad"]["length_m"], all_data["Hibrit (PSO + L-BFGS-B)"]["uzunluk_m"])
        self.assertTrue(all_data["Hibrit (PSO + L-BFGS-B)"]["guvenlik_3m_saglandi"])
        self.assertIn("guvenlik_3m_saglandi", all_data["Hibrit (PSO + Armijo GD)"])
        for fig_name in (
            "fig1_3d_trajectories.png",
            "fig2_top_and_altitude.png",
            "fig3_curvature_and_smoothness.png",
            "fig4_convergence_and_metrics.png",
        ):
            self.assertTrue(os.path.isfile(os.path.join(res_dir, "figures", fig_name)))

    # TEST: Güvenlik kapısı kötü rotayı reddedip iyi rotayı kabul ediyor mu?
    def test_mandatory_safety_acceptance_gate_rejects_unsafe_and_accepts_hybrid(self):
        np.random.seed(42)
        duz_ctrl = np.linspace(sim.BASLANGIC, sim.HEDEF, 20)
        Q_pg, _, _, _, _, _, _ = sim.gradyan_bspline_optimize_et(duz_ctrl, engel_agirlik=28.0, yontem="lbfgs")
        gate_pg = sim.guvenlik_kabul_kontrolu(Q_pg, bspline=True)
        self.assertFalse(gate_pg["kabul_edildi"])
        self.assertFalse(gate_pg["carpisma_yok"])

        wps, _, _ = sim.pso_calistir(n_wp=6, n_parcacik=60, n_iter=120)
        ctrl = sim.cokgen_ornekle(wps, n_ornek=20)
        Q_hyb, _, _, _, _, _, _ = sim.gradyan_bspline_optimize_et(ctrl, engel_agirlik=28.0, yontem="lbfgs")
        gate_hyb = sim.guvenlik_kabul_kontrolu(Q_hyb, bspline=True)
        self.assertTrue(gate_hyb["kabul_edildi"])
        self.assertTrue(gate_hyb["carpisma_yok"])
        self.assertGreaterEqual(gate_hyb["min_aciklik_m"], sim.GUVENLIK_PAYI)
        self.assertGreater(gate_hyb["degerlendirilen_nokta"], 10000)

    # TEST: 8 yöntemin güvenli/güvensiz sınıflaması ve CSV dosyaları doğru mu?
    def test_all_eight_optimizers_safety_classification_and_csv_consistency(self):
        res_dir = os.path.join(ROOT, "results")
        with open(os.path.join(res_dir, "all_optimizers_summary.json"), encoding="utf-8") as f:
            all_data = json.load(f)
        self.assertEqual(len(all_data), 8)
        self.assertTrue(all_data["Hibrit (PSO + L-BFGS-B)"]["guvenlik_3m_saglandi"])
        self.assertTrue(all_data["Hibrit (PSO + Adam)"]["guvenlik_3m_saglandi"])
        self.assertFalse(all_data["Sadece Gradyan (L-BFGS-B)"]["guvenlik_3m_saglandi"])
        self.assertLess(all_data["Sadece Gradyan (L-BFGS-B)"]["min_aciklik_10k_m"], 0.0)
        self.assertFalse(all_data["Hibrit (PSO + Armijo GD)"]["guvenlik_3m_saglandi"])
        self.assertFalse(all_data["Hibrit (PSO + Nesterov)"]["guvenlik_3m_saglandi"])
        self.assertTrue(all_data["Hibrit (GA + L-BFGS-B)"]["guvenlik_3m_saglandi"])

        with open(os.path.join(res_dir, "comparison.csv"), encoding="utf-8") as f:
            comp_rows = list(csv.DictReader(f))
        self.assertEqual(len(comp_rows), 3)
        comp_by_m = {r["method"]: r for r in comp_rows}
        for row in comp_rows:
            self.assertTrue(np.isfinite(float(row["uzunluk_m"])))
            self.assertTrue(np.isfinite(float(row["min_aciklik_10k_m"])))
            self.assertTrue(np.isfinite(float(row["jerk_kare_ort_param"])))
            self.assertIn(row["guvenlik_3m_saglandi"], ("True", "False"))
        for m_name in ("Sadece Gradyan (L-BFGS-B)", "Sadece PSO", "Hibrit (PSO + L-BFGS-B)"):
            self.assertEqual(float(comp_by_m[m_name]["sure_s"]), all_data[m_name]["sure_s"])
            self.assertEqual(comp_by_m[m_name]["egri_tipi"], all_data[m_name]["egri_tipi"])

        with open(os.path.join(res_dir, "all_optimizers_comparison.csv"), encoding="utf-8") as f:
            all_rows = list(csv.DictReader(f))
        self.assertEqual(len(all_rows), 8)
        for row in all_rows:
            m_name = row["method"]
            self.assertAlmostEqual(float(row["uzunluk_m"]), all_data[m_name]["uzunluk_m"], places=2)
            self.assertAlmostEqual(float(row["min_aciklik_10k_m"]), all_data[m_name]["min_aciklik_10k_m"], places=4)
            self.assertEqual(row["guvenlik_3m_saglandi"] == "True", all_data[m_name]["guvenlik_3m_saglandi"])

    # TEST: Harita (CBS) senaryolarının kayıtlı sonuçları şartları sağlıyor mu?
    def test_cbs_corridor_results_invariants(self):
        cbs_dir = os.path.join(os.path.dirname(ROOT), "CBS")
        cbs_path = os.path.join(cbs_dir, "cbs_corridor_results.json")
        cbs_csv = os.path.join(cbs_dir, "cbs_corridor_results.csv")
        self.assertTrue(os.path.isfile(cbs_path), f"Missing {cbs_path}")
        self.assertTrue(os.path.isfile(cbs_csv), f"Missing {cbs_csv}")
        with open(cbs_path, encoding="utf-8") as f:
            rows = json.load(f)
        with open(cbs_csv, encoding="utf-8") as f:
            csv_rows = list(csv.DictReader(f))
        self.assertEqual(len(rows), 8)
        self.assertEqual(len(csv_rows), 8)
        by_id = {r["scenario"]: r for r in rows}
        for r in rows:
            self.assertFalse(r["has_nan"], f"NaN in CBS scenario {r['scenario']}")
            self.assertGreater(r["hybrid_length_km"], 0.0)
            if r["active_obstacles"] > 0:
                self.assertIsNotNone(r["min_clearance_km"], f"Expected non-null clearance for {r['scenario']}")
                self.assertGreater(r["min_clearance_km"], 0.0, f"Collision in CBS scenario {r['scenario']}")
                self.assertTrue(r["safety_6km_met"], f"{r['scenario']} failed 6 km clearance: {r['min_clearance_km']}")
        self.assertIn("dateline_180", by_id)
        self.assertEqual(by_id["dateline_180"]["active_obstacles"], 0)
        self.assertIsNone(by_id["dateline_180"]["min_clearance_km"])
        self.assertIsNone(by_id["dateline_180"]["safety_6km_met"])



    # TEST: İlk deneme başarısız olunca kurtarma mekanizması devreye giriyor mu?
    def test_fallback_reoptimization_recovers_from_low_w_obs(self):
        """Güvenlik kapısı ilk denemede başarısız olursa otomatik ceza artırımıyla güvenli rota üretmelidir."""
        res = sim.hibrit_guvenli_rota_uret(
            tohum=42, baslangic_engel_agirlik=1.0, max_deneme=5
        )
        self.assertTrue(res["kabul"]["kabul_edildi"])
        self.assertGreaterEqual(res["kabul"]["min_aciklik_m"], sim.GUVENLIK_PAYI)
        self.assertGreater(res["deneme_sayisi"], 1)
        self.assertGreater(res["sure_s"], res["son_deneme_sure_s"])
        self.assertGreater(res["toplam_grad_time_s"], res["grad_time_s"])


    # TEST: Hiçbir deneme güvenli değilse kod hata veriyor mu?
    def test_mandatory_safety_raises_runtime_error_when_all_attempts_fail(self):
        """zorunlu_kabul=True (varsayılan) iken tüm denemeler başarısız olursa RuntimeError fırlatmalıdır."""
        with self.assertRaises(RuntimeError):
            sim.hibrit_guvenli_rota_uret(
                tohum=42,
                baslangic_engel_agirlik=1.0,
                baslangic_parcacik=15,
                n_iter_pso=20,
                max_deneme=1,
                guvenlik_payi=999.0,
            )


    # TEST: Geçersiz deneme sayısı reddediliyor mu?
    def test_hibrit_guvenli_rota_uret_rejects_invalid_max_deneme(self):
        """max_deneme < 1 verildiğinde ValueError fırlatmalıdır."""
        for bad_val in (0, -1, 1.5, True, "2"):
            with self.assertRaises(ValueError):
                sim.hibrit_guvenli_rota_uret(max_deneme=bad_val)



    # TEST: Başarısız denemelerin süreleri de toplam süreye ekleniyor mu?
    def test_failed_recovery_accumulates_total_time_in_best_candidate(self):
        """zorunlu_kabul=False iken tüm denemeler başarısız olsa bile en_iyi tüm denemelerin toplam süresini taşımalıdır."""
        res = sim.hibrit_guvenli_rota_uret(
            tohum=13,
            baslangic_parcacik=12,
            n_iter_pso=20,
            max_deneme=2,
            guvenlik_payi=10.0,
            zorunlu_kabul=False,
        )
        self.assertFalse(res["guvenli"])
        self.assertEqual(res["deneme_sayisi"], 2)
        self.assertAlmostEqual(res["sure_s"], res["optimization_time_s"], places=9)
        self.assertGreater(res["safety_check_time_s"], 0.0)
        self.assertGreater(res["total_pipeline_time_s"], res["optimization_time_s"])
        self.assertGreater(res["optimization_time_s"], res["son_deneme_sure_s"])
        self.assertGreater(res["toplam_grad_time_s"], res["grad_time_s"])

    # TEST: Yakınsama bilgisi (iterasyon sayısı, durum) doğru dönüyor mu?
    def test_lbfgs_convergence_metadata_and_strict_flag(self):
        """L-BFGS-B yakınsama meta verileri (nit, fun, status, message) kaydedilmeli ve zorunlu_yakinsama=True denetlenmelidir."""
        np.random.seed(42)
        duz_ctrl = np.linspace(sim.BASLANGIC, sim.HEDEF, 20)
        *_, meta = sim.gradyan_bspline_optimize_et(
            duz_ctrl, engel_agirlik=28.0, yontem="lbfgs", return_meta=True
        )
        self.assertIsNotNone(meta)
        for key in ("success", "status", "nit", "fun", "message"):
            self.assertIn(key, meta)
        self.assertGreater(meta["nit"], 0)
        self.assertTrue(meta["success"])
        self.assertEqual(meta["status"], 0)
        sim.gradyan_bspline_optimize_et(
            duz_ctrl, engel_agirlik=28.0, yontem="lbfgs", zorunlu_yakinsama=True
        )

    # TEST: GA + L-BFGS-B birlikte güvenli rota üretiyor mu?
    def test_ga_plus_lbfgs_b_live_optimization(self):
        """GA + L-BFGS-B birleşimi canlı olarak çalıştırılıp güvenlik kapısı ile değerlendirilebilmelidir."""
        np.random.seed(42)
        wps_ga, _, _ = sim.ga_calistir(n_wp=6, n_birey=60, n_nesil=120)
        ga_ctrl = sim.cokgen_ornekle(wps_ga, n_ornek=20)
        Q_ga, P_ga, V_ga, A_ga, J_ga, _, _ = sim.gradyan_bspline_optimize_et(
            ga_ctrl, engel_agirlik=28.0, yontem="lbfgs"
        )
        metrik = sim.metrik_hesapla(P_ga, V_ga, A_ga, J_ga)
        kabul = sim.guvenlik_kabul_kontrolu(Q_ga, bspline=True)
        self.assertLess(metrik["maks_donus_deg"], 5.0)
        self.assertLess(metrik["maks_egrilik"], 0.05)
        self.assertGreaterEqual(kabul["min_aciklik_m"], sim.GUVENLIK_PAYI)
        self.assertTrue(kabul["kabul_edildi"])



    # TEST: Sayısal türevde adım aralığı doğru mu?
    def test_metrik_hesapla_uses_exact_linspace_step_du(self):
        """V/A/J verilmediğinde sayısal türev adım aralığı du = 1 / (N - 1) olmalıdır."""
        N = 11
        u = np.linspace(0.0, 1.0, N)
        pts = np.column_stack([5.0 * (u ** 2), np.zeros(N), np.zeros(N)])
        du_exact = 1.0 / (N - 1)
        V_ref = np.gradient(pts, du_exact, axis=0)
        A_ref = np.gradient(V_ref, du_exact, axis=0)
        expected_acc = round(float(np.sqrt(np.mean(np.sum(A_ref ** 2, axis=1)))), 2)
        m = sim.metrik_hesapla(pts)
        self.assertAlmostEqual(m["acc_rms"], expected_acc, places=2)
        self.assertLess(abs(m["acc_rms"] - expected_acc), 1e-6)



    # TEST: Yakınsama bilgisi dönüş değeriyle mi geliyor (gizli global durum yok mu)?
    def test_gradyan_return_meta_without_mutable_attrs(self):
        self.assertFalse(hasattr(sim.gradyan_bspline_optimize_et, "son_lbfgs_durum"))
        self.assertFalse(hasattr(sim.gradyan_bspline_optimize_et, "_cached_pg_lbfgs_meta"))
        self.assertFalse(hasattr(sim.gradyan_bspline_optimize_et, "_cached_hyb_lbfgs_meta"))
        duz = sim.cokgen_ornekle(np.vstack([sim.BASLANGIC, sim.HEDEF]), n_ornek=20)
        res = sim.gradyan_bspline_optimize_et(duz, engel_agirlik=28.0, yontem="lbfgs", return_meta=True)
        self.assertEqual(len(res), 8)
        self.assertIsInstance(res[7], dict)
        self.assertIn("success", res[7])

    # TEST: Harita sayfasında çözücü ve "sentetik veri" etiketleri yerinde mi?
    def test_cbs_html_solver_and_synthetic_labels_present(self):
        cbs_html = os.path.join(os.path.dirname(ROOT), "CBS", "iha_turkiye_harita_rota_planlama.html")
        self.assertTrue(os.path.isfile(cbs_html))
        with open(cbs_html, encoding="utf-8") as f:
            html = f.read()
        self.assertEqual(html.count("<script"), html.count("</script>"))
        self.assertIn("Sentetik Bölgesel Arazi", html)
        self.assertIn("BB-Momentum", html)
        self.assertIn('option value="lbfgs"', html)
        self.assertIn("lbfgsYon", html)
        self.assertIn('if (solverType === "lbfgs")', html)
        self.assertIn("Armijo koşulu", html)
        # İlk option selected olmadığı için select'in varsayılanı L-BFGS olmalıdır.
        self.assertLess(html.index('<option value="lbfgs">'), html.index('<option value="bb">'))

        cbs_dir = os.path.join(os.path.dirname(ROOT), "CBS")
        result_path = os.path.join(cbs_dir, "cbs_corridor_results_lbfgs.json")
        self.assertTrue(os.path.isfile(result_path), f"Missing {result_path}")
        with open(result_path, encoding="utf-8") as f:
            rows = json.load(f)

        expected_scenarios = [
            "kocaeli_ankara",
            "istanbul_bursa",
            "ankara_konya",
            "izmir_antalya",
            "erzurum_trabzon",
        ]
        self.assertEqual([row["scenario"] for row in rows], expected_scenarios)
        self.assertEqual(len(rows), 5)

        numeric_fields = (
            "hybrid_length_km",
            "min_clearance_km",
            "max_curvature",
            "max_slope_deg",
        )
        for row in rows:
            self.assertEqual(row["solver"], "lbfgs_web")
            self.assertIs(row["safety_6km_met"], True, f"{row['scenario']} failed 6 km safety gate")
            for field in numeric_fields:
                value = row[field]
                self.assertIsInstance(value, (int, float), f"{row['scenario']} missing {field}")
                self.assertTrue(np.isfinite(value), f"{row['scenario']} has non-finite {field}")
            self.assertGreater(row["hybrid_length_km"], 0.0)
            self.assertGreaterEqual(row["min_clearance_km"], 6.0)
            self.assertGreaterEqual(row["max_curvature"], 0.0)
            self.assertGreaterEqual(row["max_slope_deg"], 0.0)


    # TEST: guvenlik_kabul_kontrolu geçersiz parametrelerde ValueError fırlatıyor mu?
    def test_hybrid_propagates_pso_safety_target(self):
        captured = {}
        waypoints = np.linspace(sim.BASLANGIC, sim.HEDEF, 8)

        def fake_pso_calistir(**kwargs):
            captured["guvenlik_hedefi"] = kwargs["guvenlik_hedefi"]
            return waypoints, [], 0.0

        def fake_smoother(control_points, **kwargs):
            points = np.asarray(control_points, dtype=float)
            zeros = np.zeros_like(points)
            return points, points, zeros, zeros, zeros, [0.0], 0.0, {"success": True}

        def fake_safety_gate(*args, **kwargs):
            return {"kabul_edildi": True, "min_aciklik_m": 3.5}

        with patch.object(sim, "pso_calistir", side_effect=fake_pso_calistir), \
             patch.object(sim, "gradyan_bspline_optimize_et", side_effect=fake_smoother), \
             patch.object(sim, "guvenlik_kabul_kontrolu", side_effect=fake_safety_gate):
            result = sim.hibrit_guvenli_rota_uret(
                tohum=7,
                max_deneme=1,
                pso_guvenlik_hedefi=sim.GUVENLIK_PAYI + 0.72,
            )

        self.assertAlmostEqual(captured["guvenlik_hedefi"], 3.72)
        self.assertTrue(result["guvenli"])

    def test_safety_gate_accepts_zero_adaptive_subdivisions(self):
        ctrl = np.linspace(sim.BASLANGIC, sim.HEDEF, 20)
        result = sim.guvenlik_kabul_kontrolu(
            ctrl,
            bspline=True,
            n_yogun=500,
            adaptif_alt_bolum=0,
        )
        self.assertEqual(result["degerlendirilen_nokta"], 500)

    def test_safety_gate_rejects_invalid_parameters(self):
        ctrl = np.linspace(sim.BASLANGIC, sim.HEDEF, 20)
        for bad_margin in (True, False, 0, 0.0, -1.0, float("nan")):
            with self.subTest(guvenlik_payi=bad_margin), self.assertRaises(ValueError):
                sim.guvenlik_kabul_kontrolu(ctrl, bspline=True, guvenlik_payi=bad_margin)
        for bad_n in (True, False, 1, 0, 10.5):
            with self.subTest(n_yogun=bad_n), self.assertRaises(ValueError):
                sim.guvenlik_kabul_kontrolu(ctrl, bspline=True, n_yogun=bad_n)
        for bad_sub in (True, False, -1, 2.5):
            with self.subTest(adaptif_alt_bolum=bad_sub), self.assertRaises(ValueError):
                sim.guvenlik_kabul_kontrolu(ctrl, bspline=True, adaptif_alt_bolum=bad_sub)
                
# TEST: Enerji modelinin, cevabı elle bilinen basit rotalarda doğru sonuç verdiğini kontrol eder.
class TestEnerjiModeli(unittest.TestCase):
    def setUp(self):
        import enerji_modeli
        self.em = enerji_modeli
        self.p = enerji_modeli.EnerjiParametreleri()

    def test_duz_ucus_analitik(self):
        # 100 m düz uçuş: 2,5 s hızlanma + 7,5 s seyir + 2,5 s frenleme = 12,5 s
        r = self.em.cokgen_enerjisi([[0, 0, 10], [100, 0, 10]])
        self.assertAlmostEqual(r["sure_s"], 12.5, places=1)
        self.assertAlmostEqual(r["e_hizlanma_J"], 0.5 * 1.5 * 100 / 0.7, places=1)
        self.assertAlmostEqual(r["e_tirmanis_J"], 0.0, places=6)

    def test_tirmanis_enerjisi(self):
        r = self.em.cokgen_enerjisi([[0, 0, 0], [100, 0, 20]])
        self.assertAlmostEqual(r["e_tirmanis_J"], 1.5 * 9.81 * 20 / 0.7, places=3)

    def test_keskin_kose_daha_pahali(self):
        duz = self.em.cokgen_enerjisi([[0, 0, 0], [50, 0, 0], [100, 0, 0]])
        kose = self.em.cokgen_enerjisi([[0, 0, 0], [50, 0, 0], [50, 50, 0]])
        self.assertAlmostEqual(duz["uzunluk_m"], kose["uzunluk_m"], places=6)
        self.assertGreater(kose["enerji_J"], duz["enerji_J"])

    def test_bspline_duz_cizgi_cokgenle_ayni(self):
        Q = np.linspace([0, 0, 10], [100, 0, 10], 20)
        a = self.em.bspline_enerjisi(Q)
        b = self.em.cokgen_enerjisi([[0, 0, 10], [100, 0, 10]])
        self.assertAlmostEqual(a["enerji_J"] / b["enerji_J"], 1.0, places=2)


class TestEnergyExperimentFairness(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from experiments import enerji_deneyi
        cls.energy = enerji_deneyi

    def test_pso_energy_baseline_uses_shared_target_and_requires_safety(self):
        route = np.array([[0.0, 0.0, 10.0], [100.0, 0.0, 10.0]])
        with patch.object(self.energy.sim, "pso_calistir", return_value=(route, [], 0.01)) as pso, patch.object(
            self.energy.sim, "guvenlik_kabul_kontrolu",
            return_value={"kabul_edildi": True, "min_aciklik_m": 3.5},
        ):
            result = self.energy.pso_guvenli_waypointler(seed=7)
        self.assertTrue(np.array_equal(result, route))
        self.assertEqual(pso.call_args.kwargs["guvenlik_hedefi"], self.energy.OPTIMIZATION_CLEARANCE_TARGET_M)

    def test_pso_energy_baseline_rejects_all_unsafe_attempts(self):
        route = np.array([[0.0, 0.0, 10.0], [100.0, 0.0, 10.0]])
        with patch.object(self.energy.sim, "pso_calistir", return_value=(route, [], 0.01)) as pso, patch.object(
            self.energy.sim, "guvenlik_kabul_kontrolu",
            return_value={"kabul_edildi": False, "min_aciklik_m": 2.5},
        ):
            with self.assertRaises(RuntimeError):
                self.energy.pso_guvenli_waypointler(seed=7, max_deneme=2)
        self.assertEqual(pso.call_count, 2)

    def test_hybrid_energy_route_uses_same_target_and_mandatory_gate(self):
        route = {"Q": np.zeros((4, 3)), "kabul": {"kabul_edildi": True}}
        with patch.object(self.energy.sim, "hibrit_guvenli_rota_uret", return_value=route) as hybrid:
            result = self.energy.hibrit_guvenli_rota(seed=11)
        self.assertIs(result, route)
        self.assertEqual(hybrid.call_args.kwargs["pso_guvenlik_hedefi"], self.energy.OPTIMIZATION_CLEARANCE_TARGET_M)
        self.assertTrue(hybrid.call_args.kwargs["zorunlu_kabul"])


# TEST: Gerçek arazi (USGS DEM) modülünün verisini, gradyanını ve hibrit çözümünü kontrol eder.
class TestGercekArazi(unittest.TestCase):
    def setUp(self):
        import gercek_arazi
        self.g = gercek_arazi

    def test_gercek_veri_yukleniyor(self):
        self.assertEqual(self.g.YUKSEKLIK.shape, (344, 403))
        self.assertAlmostEqual(self.g.YUKSEKLIK.min(), 0.236)
        self.assertAlmostEqual(self.g.YUKSEKLIK.max(), 1.076)

    def test_analitik_gradyan_sonlu_farkla_uyusuyor(self):
        g, n = self.g, 12
        B = g.bspline_matrisi(n, 120)
        D2 = np.diff(np.eye(n), 2, axis=0)
        z = np.linspace(g.BASLANGIC, g.HEDEF, n)[1:-1].ravel()
        _, ana = g.amac_ve_gradyan(z, n, B, D2)
        eps = 1e-6
        say = np.array([(g.amac_ve_gradyan(z + eps * e, n, B, D2)[0] - g.amac_ve_gradyan(z - eps * e, n, B, D2)[0]) / (2 * eps)
                        for e in np.eye(len(z))])
        self.assertLess(np.linalg.norm(ana - say) / np.linalg.norm(say), 1e-4)

    def test_hibrit_rota_guvenli(self):
        r = self.g.coz("hibrit", seed=0)
        self.assertTrue(r["guvenli"])
        self.assertGreaterEqual(self.g.min_aciklik(r["P"]), self.g.PAY)


if __name__ == "__main__":
    unittest.main()
