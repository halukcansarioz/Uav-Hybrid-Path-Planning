"""Tests for conservative continuous clearance certification."""
import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from surekli_guvenlik import (
    check_bspline_continuous_safety,
    check_polyline_continuous_safety,
)


class TestContinuousSafety(unittest.TestCase):
    def setUp(self):
        self.cylinder = [(5.0, 0.0, 1.0, 10.0)]

    def test_detects_collision_between_safe_endpoints(self):
        path = np.array([[0.0, 0.0, 5.0], [10.0, 0.0, 5.0]])
        self.assertGreater(5.0 - 0.0 - 1.0, 0.0)  # route endpoints are outside the cylinder
        result = check_polyline_continuous_safety(
            path, self.cylinder, safety_margin_m=1.0
        )
        self.assertFalse(result["safe"])
        self.assertEqual(result["status"], "collision_or_margin_violation")
        self.assertLess(result["min_sampled_clearance_m"], 0.0)

    def test_certifies_safe_polyline_with_conservative_lower_bound(self):
        path = np.array([[0.0, 4.0, 5.0], [10.0, 4.0, 5.0]])
        result = check_polyline_continuous_safety(
            path, self.cylinder, safety_margin_m=2.5
        )
        self.assertTrue(result["certified"])
        self.assertTrue(result["safe"])
        self.assertGreaterEqual(result["certified_min_clearance_m"], 2.5)
        self.assertLessEqual(result["certified_min_clearance_m"], 3.0 + 1e-9)

    def test_bounded_uncertainty_is_subtracted_before_certification(self):
        path = np.array([[0.0, 4.0, 5.0], [10.0, 4.0, 5.0]])
        rejected = check_polyline_continuous_safety(
            path, self.cylinder, safety_margin_m=2.5, uncertainty_margin_m=0.6
        )
        self.assertFalse(rejected["safe"])
        self.assertEqual(rejected["status"], "collision_or_margin_violation")
        self.assertAlmostEqual(
            rejected["uncertainty_adjusted_min_sampled_clearance_m"], 2.4, places=8
        )

        accepted = check_bspline_continuous_safety(
            [[0.0, 4.0, 5.0], [2.0, 4.0, 5.0], [4.0, 4.0, 5.0],
             [6.0, 4.0, 5.0], [8.0, 4.0, 5.0]],
            self.cylinder,
            safety_margin_m=2.5,
            uncertainty_margin_m=0.4,
        )
        self.assertTrue(accepted["certified"])
        self.assertGreaterEqual(accepted["certified_min_clearance_m"], 2.5)

    def test_detects_collision_inside_cubic_bspline_span(self):
        control_points = np.array(
            [[0.0, 0.0, 5.0], [2.0, 0.0, 5.0], [4.0, 0.0, 5.0],
             [6.0, 0.0, 5.0], [8.0, 0.0, 5.0]]
        )
        result = check_bspline_continuous_safety(
            control_points, self.cylinder, safety_margin_m=0.5
        )
        self.assertFalse(result["safe"])
        self.assertEqual(result["status"], "collision_or_margin_violation")

    def test_certifies_safe_cubic_bspline(self):
        control_points = np.array(
            [[0.0, 4.0, 5.0], [2.0, 4.0, 5.0], [4.0, 4.0, 5.0],
             [6.0, 4.0, 5.0], [8.0, 4.0, 5.0]]
        )
        result = check_bspline_continuous_safety(
            control_points, self.cylinder, safety_margin_m=2.5
        )
        self.assertTrue(result["certified"])
        self.assertTrue(result["safe"])
        self.assertGreaterEqual(result["certified_min_clearance_m"], 2.5)

    def test_depth_exhaustion_is_uncertain_not_safe(self):
        path = np.array([[0.0, 4.0, 5.0], [10.0, 4.0, 5.0]])
        result = check_polyline_continuous_safety(
            path, self.cylinder, safety_margin_m=2.5, max_depth=0
        )
        self.assertFalse(result["safe"])
        self.assertFalse(result["certified"])
        self.assertEqual(result["status"], "uncertain_not_certified")

    def test_empty_obstacle_set_is_trivially_certified(self):
        path = np.array([[0.0, 0.0, 5.0], [10.0, 0.0, 5.0]])
        result = check_polyline_continuous_safety(path, [], safety_margin_m=3.0)
        self.assertTrue(result["safe"])
        self.assertTrue(result["certified"])
        self.assertEqual(result["status"], "no_obstacles")

    def test_invalid_inputs_are_rejected(self):
        with self.assertRaises(ValueError):
            check_polyline_continuous_safety([[0, 0], [1, 1]], self.cylinder)
        with self.assertRaises(ValueError):
            check_polyline_continuous_safety(
                [[0, 0, 0], [1, 0, 0]], [(0, 0, 0, 5)]
            )
        with self.assertRaises(ValueError):
            check_bspline_continuous_safety(
                [[0, 0, 0], [1, 0, 0], [2, 0, 0]], self.cylinder, degree=3
            )
        for invalid in (-0.1, float("inf"), float("nan"), True):
            with self.subTest(uncertainty_margin_m=invalid):
                with self.assertRaises(ValueError):
                    check_polyline_continuous_safety(
                        [[0, 4, 5], [10, 4, 5]],
                        self.cylinder,
                        uncertainty_margin_m=invalid,
                    )


if __name__ == "__main__":
    unittest.main()
