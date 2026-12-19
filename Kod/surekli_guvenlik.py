"""Conservative continuous-clearance checks for 3D polylines and B-splines.

The checker uses the 1-Lipschitz property of signed distance to a closed obstacle
set and a certified upper bound on the curve speed over each knot/segment span.
A span is accepted only when its entire clearance lower bound meets the margin.
Depth/budget exhaustion is reported as inconclusive (and therefore unsafe).
"""
from __future__ import annotations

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
