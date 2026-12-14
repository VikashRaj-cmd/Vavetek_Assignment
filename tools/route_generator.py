from __future__ import annotations

from typing import Any

from .geometry import TOL, distance, point_in_bounds, to_point


def _clamp(v: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, v))


def _fmt_point(p: tuple[float, float, float]) -> list[float]:
    # keep numbers clean but not over-rounded
    return [round(float(x) + 1e-12, 6) for x in p]


def _within_bounds_point(p: tuple[float, float, float], bmin: tuple[float, float, float], bmax: tuple[float, float, float]) -> bool:
    return point_in_bounds(p, bmin, bmax, tol=TOL)


def _make_route(start: tuple[float, float, float], goal: tuple[float, float, float], mids: list[tuple[float, float, float]]) -> list[list[float]]:
    pts = [start] + mids + [goal]
    # remove consecutive duplicates
    cleaned: list[tuple[float, float, float]] = []
    for p in pts:
        if not cleaned or distance(cleaned[-1], p) > 1e-9:
            cleaned.append(p)
    return [_fmt_point(p) for p in cleaned]


def _obstacle_inflated(ob: dict[str, Any], clearance: float) -> tuple[tuple[float, float, float], tuple[float, float, float]]:
    mn = to_point(ob["min"])
    mx = to_point(ob["max"])
    return (
        (mn[0] - clearance, mn[1] - clearance, mn[2] - clearance),
        (mx[0] + clearance, mx[1] + clearance, mx[2] + clearance),
    )


def _route_len(waypoints: list[list[float]]) -> float:
    total = 0.0
    for i in range(len(waypoints) - 1):
        total += distance(waypoints[i], waypoints[i + 1])
    return total


def generate_candidates(constraints: dict[str, Any], strategy: str = "auto", attempt: int = 1, max_candidates: int = 5) -> list[dict[str, Any]]:
    """Generate deterministic candidate routes.

    Returns list of dicts: {id_hint, strategy, waypoints}
    """
    start = to_point(constraints["start"])
    goal = to_point(constraints["goal"])
    bounds = constraints.get("bounds", {})
    bmin = to_point(bounds.get("min", constraints.get("bounds_min", [0, 0, 0])))
    bmax = to_point(bounds.get("max", constraints.get("bounds_max", [10, 10, 10])))
    max_altitude = float(constraints["max_altitude"])
    max_distance = float(constraints.get("max_distance", 1e9))
    clearance = float(constraints.get("clearance", 0.0))
    obstacles = list(constraints.get("obstacles", []))

    # margin grows slightly with attempts to explore alternatives
    margins = [0.1, 0.3, 0.6, 1.0, 1.5, 2.0]
    m = margins[min(max(attempt - 1, 0), len(margins) - 1)]

    candidates: list[dict[str, Any]] = []

    def add(strategy_name: str, mids: list[tuple[float, float, float]]):
        # clamp mids to bounds and altitude
        clamped: list[tuple[float, float, float]] = []
        for p in mids:
            cp = (
                _clamp(p[0], bmin[0], bmax[0]),
                _clamp(p[1], bmin[1], bmax[1]),
                _clamp(p[2], bmin[2], min(bmax[2], max_altitude)),
            )
            clamped.append(cp)
        wps = _make_route(start, goal, clamped)
        if len(wps) < 2 or len(wps) > 30:
            return
        # basic sanity: all points in bounds/altitude
        ok = True
        for wp in wps:
            if not _within_bounds_point(to_point(wp), bmin, bmax):
                ok = False
                break
            if wp[2] > max_altitude + TOL:
                ok = False
                break
        if not ok:
            return
        # avoid exact duplicates
        for c in candidates:
            if c["waypoints"] == wps:
                return
        candidates.append({"strategy": strategy_name, "waypoints": wps, "length_est": _route_len(wps)})

    # Strategy 1: direct
    if strategy in ("auto", "direct"):
        add("direct", [])

    # Determine obstacle to route around: use all obstacles but create detours based on blocking ones.
    # A simple heuristic: any obstacle whose inflated x-range overlaps the start-goal x corridor.
    blocking = []
    for ob in obstacles:
        inf_min, inf_max = _obstacle_inflated(ob, clearance)
        # overlaps segment in x projection broadly
        min_x = min(start[0], goal[0])
        max_x = max(start[0], goal[0])
        if inf_max[0] >= min_x and inf_min[0] <= max_x:
            blocking.append(ob)
    if not blocking:
        blocking = obstacles[:]

    # If no obstacles, only direct makes sense.
    if not obstacles:
        return candidates[:max_candidates]

    # Use first blocking obstacle as primary for simple detours; also try combined extents.
    def combined_extent(obs: list[dict[str, Any]]):
        mins = [to_point(o["min"]) for o in obs]
        maxs = [to_point(o["max"]) for o in obs]
        cmin = (min(p[0] for p in mins), min(p[1] for p in mins), min(p[2] for p in mins))
        cmax = (max(p[0] for p in maxs), max(p[1] for p in maxs), max(p[2] for p in maxs))
        return cmin, cmax

    primary = blocking[0]
    pmin = to_point(primary["min"])
    pmax = to_point(primary["max"])
    cmin, cmax = combined_extent(blocking)

    # Pre/post x positions around obstacle extent
    x_pre = cmin[0] - clearance - m
    x_post = cmax[0] + clearance + m
    # keep inside bounds a bit
    x_pre = _clamp(x_pre, bmin[0] + 0.1, bmax[0] - 0.1)
    x_post = _clamp(x_post, bmin[0] + 0.1, bmax[0] - 0.1)
    # ensure ordering relative to travel direction
    if start[0] <= goal[0]:
        if x_pre >= start[0] + 0.5:
            pass
        if x_post <= goal[0] - 0.5:
            pass
    else:
        x_pre, x_post = x_post, x_pre

    z_base = _clamp(start[2], bmin[2], min(bmax[2], max_altitude))
    y_base = _clamp((start[1] + goal[1]) / 2.0, bmin[1], bmax[1])

    # Candidate generation helpers
    def add_y_detour(name: str, y_detour: float, z_level: float = z_base):
        y_detour = _clamp(y_detour, bmin[1], bmax[1])
        z_level = _clamp(z_level, bmin[2], min(bmax[2], max_altitude))
        add(name, [
            (x_pre, y_detour, z_level),
            (x_post, y_detour, z_level),
        ])

    def add_z_detour(name: str, z_level: float, y_level: float = y_base):
        z_level = _clamp(z_level, bmin[2], min(bmax[2], max_altitude))
        y_level = _clamp(y_level, bmin[1], bmax[1])
        add(name, [
            (x_pre, y_level, z_level),
            (x_post, y_level, z_level),
        ])

    def add_corner_detour(name: str, y_detour: float, z_level: float):
        y_detour = _clamp(y_detour, bmin[1], bmax[1])
        z_level = _clamp(z_level, bmin[2], min(bmax[2], max_altitude))
        # 3-point detour (over then across) can help narrow corridors
        add(name, [
            (x_pre, start[1], z_level),
            (x_pre, y_detour, z_level),
            (x_post, y_detour, z_level),
            (x_post, goal[1], z_level),
        ])

    # Y side detours around combined extent
    y_plus = cmax[1] + clearance + m
    y_minus = cmin[1] - clearance - m
    z_over = cmax[2] + clearance + m

    strategy_all = strategy == "auto"

    if strategy_all or strategy == "detour_y_plus":
        add_y_detour("detour_y_plus", y_plus, z_base)
    if strategy_all or strategy == "detour_y_minus":
        add_y_detour("detour_y_minus", y_minus, z_base)
    if strategy_all or strategy == "detour_z_over":
        add_z_detour("detour_z_over", z_over, y_base)

    # More variants with different margins to find distinct valid routes
    for extra in [0.1, 0.4, 0.8, 1.2, 1.8, 2.5]:
        if len(candidates) >= max_candidates:
            break
        if strategy_all or strategy == "detour_y_plus":
            add_y_detour(f"detour_y_plus_m{extra}", cmax[1] + clearance + extra, z_base)
        if strategy_all or strategy == "detour_y_minus":
            add_y_detour(f"detour_y_minus_m{extra}", cmin[1] - clearance - extra, z_base)
        if strategy_all or strategy == "detour_z_over":
            add_z_detour(f"detour_z_over_m{extra}", cmax[2] + clearance + extra, y_base)

    # Corner/diagonal style (can be distinct)
    if strategy_all or strategy == "corner_detour":
        add_corner_detour("corner_y_plus_over", y_plus, _clamp(start[2] + 0.0, bmin[2], min(bmax[2], max_altitude)))
        add_corner_detour("corner_y_minus_over", y_minus, _clamp(start[2] + 0.0, bmin[2], min(bmax[2], max_altitude)))
        # high diagonal
        add("diag_high_y_plus", [
            (x_pre, y_base, min(z_over, max_altitude)),
            ((x_pre + x_post) / 2.0, y_plus, min(z_over, max_altitude)),
            (x_post, y_base, min(z_over, max_altitude)),
        ])
        add("diag_high_y_minus", [
            (x_pre, y_base, min(z_over, max_altitude)),
            ((x_pre + x_post) / 2.0, y_minus, min(z_over, max_altitude)),
            (x_post, y_base, min(z_over, max_altitude)),
        ])

    # Narrow corridor attempts (useful for Case B-like scenes): scan y levels between obstacles
    if strategy_all or strategy == "corridor_scan":
        # try y values across bounds with small step
        y = bmin[1] + clearance
        while y <= bmax[1] - clearance + 1e-9:
            add_y_detour(f"corridor_y_{y:.2f}", y, z_base)
            y += 0.5
            if len(candidates) >= max_candidates * 3:
                break
        # also try z levels
        z = bmin[2]
        while z <= min(bmax[2], max_altitude) + 1e-9:
            add_z_detour(f"corridor_z_{z:.2f}", z, y_base)
            z += 0.8
            if len(candidates) >= max_candidates * 4:
                break

    # For Case B style (two obstacles split y), try the gap between them explicitly.
    if len(obstacles) >= 2 and (strategy_all or strategy == "gap_scan"):
        # Look for y gaps between obstacle y-intervals
        intervals = []
        for ob in obstacles:
            omin = to_point(ob["min"])
            omax = to_point(ob["max"])
            intervals.append((omin[1], omax[1]))
        intervals.sort()
        # gaps
        gaps = []
        prev = bmin[1]
        for a, b in intervals:
            if a > prev:
                gaps.append((prev, a))
            prev = max(prev, b)
        if prev < bmax[1]:
            gaps.append((prev, bmax[1]))
        for ga, gb in gaps:
            mid = (ga + gb) / 2.0
            for y_try in [mid, ga + clearance, gb - clearance, mid - 0.1, mid + 0.1]:
                add_y_detour(f"gap_y_{y_try:.2f}", y_try, z_base)

    # Ensure we don't return absurdly long routes first; but keep strategy diversity.
    # Keep stable order: direct first, then others.
    # Limit
    # Prefer unique strategies but allow enough candidates.
    return candidates[:max_candidates]
