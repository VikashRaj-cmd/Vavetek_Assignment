from __future__ import annotations

from typing import Any, Sequence

from .geometry import path_min_clearance, polyline_length


def route_length_m(waypoints: Sequence[Sequence[float]]) -> float:
    return polyline_length(waypoints)


def route_min_clearance_m(waypoints: Sequence[Sequence[float]], obstacles: list[dict[str, Any]], step: float = 0.02) -> float:
    return path_min_clearance(waypoints, obstacles, step=step)


def compute_route_metrics(waypoints: Sequence[Sequence[float]], obstacles: list[dict[str, Any]], step: float = 0.02) -> dict[str, float]:
    length = route_length_m(waypoints)
    clearance = route_min_clearance_m(waypoints, obstacles, step=step)
    # JSON schema allows numbers; we keep full float internally but round for output formatting at result layer.
    min_clearance = 999999.0 if clearance == float("inf") else round(clearance + 1e-12, 3)
    return {
        "length_m": round(length + 1e-12, 3),
        "min_clearance_m": min_clearance,
    }
