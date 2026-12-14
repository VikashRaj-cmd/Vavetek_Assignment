from __future__ import annotations

import math
from typing import Any, Sequence

from .geometry import (
    TOL,
    distance,
    path_min_clearance,
    point_in_bounds,
    point_to_box_distance,
    polyline_length,
    sample_polyline,
    sample_segment,
    to_point,
)


class RouteValidationError(ValueError):
    pass


def _same_point(a: Sequence[float], b: Sequence[float], tol: float = TOL) -> bool:
    return distance(a, b) <= tol


def validate_route(
    waypoints: Sequence[Sequence[float]],
    constraints: dict[str, Any],
    obstacles: Sequence[dict[str, Any]] | None = None,
    step: float = 0.02,
    tol: float = TOL,
) -> dict[str, Any]:
    """Validate a route against assignment rules.

    constraints expects keys: start, goal, bounds{min,max} or bounds_min/bounds_max, max_altitude, max_distance, clearance.
    obstacles: list of {id,min,max}. If None, uses constraints['obstacles'] or [].
    Returns dict with keys: valid(bool), checks(dict), failed_checks(list), length_m(float), min_clearance_m(float), reason(str|None).
    """
    result = {
        "valid": False,
        "checks": {
            "obstacle_clearance": False,
            "bounds": False,
            "altitude": False,
            "distance": False,
        },
        "failed_checks": [],
        "length_m": None,
        "min_clearance_m": None,
        "reason": None,
    }

    try:
        pts = [to_point(p) for p in waypoints]
    except Exception as e:
        result["reason"] = f"invalid_waypoints: {e}"
        result["failed_checks"] = ["bounds", "altitude", "distance", "obstacle_clearance"]
        return result

    if len(pts) < 2:
        result["reason"] = "route must have at least 2 waypoints"
        result["failed_checks"] = ["bounds", "altitude", "distance", "obstacle_clearance"]
        return result
    if len(pts) > 30:
        result["reason"] = "route has more than 30 waypoints"
        result["failed_checks"] = ["bounds", "altitude", "distance", "obstacle_clearance"]
        return result

    start = to_point(constraints["start"])
    goal = to_point(constraints["goal"])
    if not _same_point(pts[0], start, tol=tol):
        result["reason"] = "first waypoint must equal start"
        result["failed_checks"] = ["bounds"]
        return result
    if not _same_point(pts[-1], goal, tol=tol):
        result["reason"] = "last waypoint must equal goal"
        result["failed_checks"] = ["bounds"]
        return result

    # Bounds
    bounds = constraints.get("bounds")
    if bounds:
        bmin = to_point(bounds["min"])
        bmax = to_point(bounds["max"])
    else:
        bmin = to_point(constraints["bounds_min"])
        bmax = to_point(constraints["bounds_max"])

    max_altitude = float(constraints["max_altitude"])
    max_distance = float(constraints["max_distance"])
    clearance = float(constraints["clearance"])

    obs = list(obstacles) if obstacles is not None else list(constraints.get("obstacles", []))

    # Bounds check (all sampled points)
    bounds_ok = True
    for p in sample_polyline(pts, step=step):
        if not point_in_bounds(p, bmin, bmax, tol=tol):
            bounds_ok = False
            break
    result["checks"]["bounds"] = bounds_ok

    # Altitude check
    altitude_ok = True
    for p in sample_polyline(pts, step=step):
        if p[2] > max_altitude + tol:
            altitude_ok = False
            break
    result["checks"]["altitude"] = altitude_ok

    # Obstacle clearance check (entire path/segments)
    clearance_ok = True
    min_clearance = float("inf")
    if obs:
        min_clearance = path_min_clearance(pts, obs, step=step)
        # touching exactly clearance is valid; allow tol
        if min_clearance < clearance - tol:
            clearance_ok = False
    else:
        min_clearance = float("inf")
    result["checks"]["obstacle_clearance"] = clearance_ok
    result["min_clearance_m"] = min_clearance

    # Distance check
    length = polyline_length(pts)
    result["length_m"] = length
    distance_ok = length <= max_distance + tol
    result["checks"]["distance"] = distance_ok

    failed = [k for k, v in result["checks"].items() if not v]
    result["failed_checks"] = failed
    result["valid"] = len(failed) == 0
    if not result["valid"]:
        result["reason"] = "failed checks: " + ",".join(failed)
    return result


def validate_route_for_result(
    route_id: str,
    waypoints: Sequence[Sequence[float]],
    constraints: dict[str, Any],
    obstacles: Sequence[dict[str, Any]] | None = None,
    step: float = 0.02,
) -> dict[str, Any]:
    """Return either a valid route object (schema-shaped) or a rejected route dict."""
    v = validate_route(waypoints, constraints, obstacles=obstacles, step=step)
    if v["valid"]:
        return {
            "ok": True,
            "route": {
                "id": route_id,
                "waypoints": [list(to_point(p)) for p in waypoints],
                "length_m": round(v["length_m"] + 1e-12, 3),
                "min_clearance_m": round(v["min_clearance_m"] + 1e-12, 3) if math.isfinite(v["min_clearance_m"]) else 999999.0,
                "validation": {
                    "status": "valid",
                    "checks": {
                        "obstacle_clearance": True,
                        "bounds": True,
                        "altitude": True,
                        "distance": True,
                    },
                },
            },
        }

    return {
        "ok": False,
        "rejected": {
            "id": route_id,
            "waypoints": [list(to_point(p)) for p in waypoints],
            "failed_checks": v["failed_checks"] or ["obstacle_clearance"],
        },
        "details": v,
    }


