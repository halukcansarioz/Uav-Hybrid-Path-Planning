"""Tests for the time-parameterized kinematic trajectory postprocessor."""
import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from zaman_parametreleme import KinematikSinirlar, zaman_parametrele


class TestZamanParametreleme(unittest.TestCase):
    def test_invalid_shape_and_nonfinite_values(self):
        with self.assertRaises(ValueError):
            zaman_parametrele([[0, 0], [1, 0], [2, 0]])
        with self.assertRaises(ValueError):
            zaman_parametrele([[0, 0, 0], [1, 0, 0], [np.nan, 0, 0]])

    def test_invalid_limits(self):
        with self.assertRaises(ValueError):
            KinematikSinirlar(maks_hiz_mps=0)
        with self.assertRaises(ValueError):
            KinematikSinirlar(maks_jerk_mps3=float("inf"))

    def test_removes_consecutive_duplicate_points(self):
        path = np.array([[0, 0, 0], [1, 0, 0], [1, 0, 0], [2, 0, 0], [3, 0, 0]], dtype=float)
        timed = zaman_parametrele(path)
        self.assertEqual(len(timed.noktalar_m), 4)
        self.assertAlmostEqual(timed.noktalar_m[0, 0], 0)
        self.assertAlmostEqual(timed.noktalar_m[-1, 0], 3)

    def test_time_is_strictly_increasing_and_endpoints_stop(self):
        path = np.array([[0, 0, 0], [2, 0, 0], [4, 0, 0], [6, 0, 0], [8, 0, 0]], dtype=float)
        timed = zaman_parametrele(path)
        self.assertTrue(np.all(np.diff(timed.zaman_s) > 0))
        self.assertAlmostEqual(timed.hiz_mps[0], 0)
        self.assertAlmostEqual(timed.hiz_mps[-1], 0)
        self.assertGreater(timed.sure_s, 0)

    def test_obeys_all_sampled_limits(self):
        path = np.array(
            [[0, 0, 0], [3, 0, 1], [6, 1, 2], [9, 2, 2], [12, 2, 3], [15, 3, 4]],
            dtype=float,
        )
        limits = KinematikSinirlar(6, 1.5, 2.0, 3.0, 1.2)
        timed = zaman_parametrele(path, limits)
        self.assertTrue(timed.uygulanabilir)
        self.assertLessEqual(timed.metrikler["maks_hiz_mps"], limits.maks_hiz_mps + 1e-7)
        self.assertLessEqual(timed.metrikler["maks_dikey_hiz_mps"], limits.maks_dikey_hiz_mps + 1e-7)
        self.assertLessEqual(timed.metrikler["maks_ivme_mps2"], limits.maks_ivme_mps2 + 1e-7)
        self.assertLessEqual(timed.metrikler["maks_jerk_mps3"], limits.maks_jerk_mps3 + 1e-7)
        self.assertLessEqual(timed.metrikler["maks_yanal_ivme_mps2"], limits.maks_yanal_ivme_mps2 + 1e-7)

    def test_vertical_speed_cap_on_climb(self):
        path = np.array([[0, 0, 0], [0, 0, 2], [0, 0, 4], [0, 0, 6], [0, 0, 8]], dtype=float)
        limits = KinematikSinirlar(
            maks_hiz_mps=20,
            maks_dikey_hiz_mps=1.0,
            maks_ivme_mps2=10,
            maks_jerk_mps3=100,
            maks_yanal_ivme_mps2=10,
        )
        timed = zaman_parametrele(path, limits)
        self.assertLessEqual(timed.metrikler["maks_dikey_hiz_mps"], 1.0 + 1e-7)

    def test_tight_turn_lowers_speed_cap(self):
        straight = np.array([[0, 0, 0], [2, 0, 0], [4, 0, 0], [6, 0, 0], [8, 0, 0]], dtype=float)
        turn = np.array([[0, 0, 0], [2, 0, 0], [3, 1, 0], [3, 3, 0], [2, 4, 0]], dtype=float)
        limits = KinematikSinirlar(10, 10, 5, 50, 0.5)
        straight_timed = zaman_parametrele(straight, limits)
        turn_timed = zaman_parametrele(turn, limits)
        self.assertLess(np.min(turn_timed.hiz_mps[1:-1]), np.max(straight_timed.hiz_mps[1:-1]))


if __name__ == "__main__":
    unittest.main()
