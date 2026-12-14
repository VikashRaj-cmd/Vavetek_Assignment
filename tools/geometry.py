from __future__ import annotations

import math
from typing import Iterable, Sequence

Point = tuple[float, float, float]
Box = tuple[Point, Point]

EPS = 1e-9
TOL = 1e-6


def to_point(value: Sequence[float]) -> Point:
    if len(value) != 3:
        raise ValueError("point must have exactly 3 coordinates")
    x, y, z = (float(value[0]), float(value[1]), float(value[2]))
    for v in (x, y, z):
        if not math.isfinite(v):
            raise ValueError("point coordinates must be finite numbers")
    return (x, y, z)


def to_box(min_corner: Sequence[float], max_corner: Sequence[float]) -> Box:
    a = to_point(min_corner)
    b = to_point(max_corner)
    lo = (min(a[0], b[0]), min(a[1], b[1]), min(a[2], b[2]))
    hi = (max(a[0], b[0]), max(a[1], b[1]), max(a[2], b[2]))
    return (lo, hi)


def sub(a: Point, b: Point) -> Point:
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def add(a: Point, b: Point) -> Point:
    return (a[0] + b[0], a[1] + b[1], a[2] + b[2])


def mul(a: Point, s: float) -> Point:
    return (a[0] * s, a[1] * s, a[2] * s)


def dot(a: Point, b: Point) -> float:
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def norm(a: Point) -> float:
    return math.sqrt(dot(a, a))


def distance(a: Sequence[float], b: Sequence[float]) -> float:
    pa, pb = to_point(a), to_point(b)
    return norm(sub(pa, pb))


def clamp(value: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, value))


def point_in_bounds(point: Sequence[float], bounds_min: Sequence[float], bounds_max: Sequence[float], tol: float = TOL) -> bool:
    p = to_point(point)
    bmin = to_point(bounds_min)
    bmax = to_point(bounds_max)
    return (
        bmin[0] - tol <= p[0] <= bmax[0] + tol
        and bmin[1] - tol <= p[1] <= bmax[1] + tol
        and bmin[2] - tol <= p[2] <= bmax[2] + tol
    )


def point_to_box_distance(point: Sequence[float], box_min: Sequence[float], box_max: Sequence[float]) -> float:
    p = to_point(point)
    bmin, bmax = to_box(box_min, box_max)
    dx = 0.0
    if p[0] < bmin[0]:
        dx = bmin[0] - p[0]
    elif p[0] > bmax[0]:
        dx = p[0] - bmax[0]
    dy = 0.0
    if p[1] < bmin[1]:
        dy = bmin[1] - p[1]
    elif p[1] > bmax[1]:
        dy = p[1] - bmax[1]
    dz = 0.0
    if p[2] < bmin[2]:
        dz = bmin[2] - p[2]
    elif p[2] > bmax[2]:
        dz = p[2] - bmax[2]
    return math.sqrt(dx * dx + dy * dy + dz * dz)


def _point_to_box_distance_sq(point: Point, bmin: Point, bmax: Point) -> float:
    dx = 0.0
    if point[0] < bmin[0]:
        dx = bmin[0] - point[0]
    elif point[0] > bmax[0]:
        dx = point[0] - bmax[0]
    dy = 0.0
    if point[1] < bmin[1]:
        dy = bmin[1] - point[1]
    elif point[1] > bmax[1]:
        dy = point[1] - bmax[1]
    dz = 0.0
    if point[2] < bmin[2]:
        dz = bmin[2] - point[2]
    elif point[2] > bmax[2]:
        dz = point[2] - bmax[2]
    return dx * dx + dy * dy + dz * dz


def segment_to_box_distance(start: Sequence[float], end: Sequence[float], box_min: Sequence[float], box_max: Sequence[float]) -> float:
    """Minimum Euclidean distance between segment [start,end] and an axis-aligned box."""
    a = to_point(start)
    b = to_point(end)
    bmin, bmax = to_box(box_min, box_max)
    d = sub(b, a)
    seg_len_sq = dot(d, d)

    # Degenerate segment.
    if seg_len_sq <= EPS * EPS:
        return math.sqrt(_point_to_box_distance_sq(a, bmin, bmax))

    # Candidate t values: endpoints and axis-plane crossings.
    ts = [0.0, 1.0]
    for i in range(3):
        if abs(d[i]) > EPS:
            for v in (bmin[i], bmax[i]):
                t = (v - a[i]) / d[i]
                if 0.0 <= t <= 1.0:
                    ts.append(t)
    # Clamp and unique-sort.
    ts = sorted({min(1.0, max(0.0, t)) for t in ts})

    best_sq = float("inf")
    for t in ts:
        p = (a[0] + d[0] * t, a[1] + d[1] * t, a[2] + d[2] * t)
        best_sq = min(best_sq, _point_to_box_distance_sq(p, bmin, bmax))

    # Check quadratic minima inside intervals where active outside-axes set is constant.
    for i in range(len(ts) - 1):
        t0, t1 = ts[i], ts[i + 1]
        if t1 - t0 <= 1e-12:
            continue
        tm = (t0 + t1) * 0.5
        pm = (a[0] + d[0] * tm, a[1] + d[1] * tm, a[2] + d[2] * tm)
        aa = 0.0
        bb = 0.0
        for axis in range(3):
            v = pm[axis]
            if v < bmin[axis]:
                aa += d[axis] * d[axis]
                bb += 2.0 * d[axis] * (a[axis] - bmin[axis])
            elif v > bmax[axis]:
                aa += d[axis] * d[axis]
                bb += 2.0 * d[axis] * (a[axis] - bmax[axis])
            # inside box on this axis contributes 0
        if aa > 1e-12:
            t_star = -bb / (2.0 * aa)
            if t0 < t_star < t1:
                p = (a[0] + d[0] * t_star, a[1] + d[1] * t_star, a[2] + d[2] * t_star)
                best_sq = min(best_sq, _point_to_box_distance_sq(p, bmin, bmax))

    return math.sqrt(max(0.0, best_sq))


def sample_segment(start: Sequence[float], end: Sequence[float], step: float = 0.02) -> list[Point]:
    """Sample points along a segment including both endpoints."""
    if step <= 0:
        raise ValueError("step must be > 0")
    a = to_point(start)
    b = to_point(end)
    d = sub(b, a)
    length = norm(d)
    if length <= EPS:
        return [a]
    n = max(1, int(math.ceil(length / step)))
    points: list[Point] = []
    for i in range(n + 1):
        t = i / n
        # Ensure final point is exact end.
        if i == n:
            points.append(b)
        else:
            points.append((a[0] + d[0] * t, a[1] + d[1] * t, a[2] + d[2] * t))
    return points


def sample_polyline(waypoints: Sequence[Sequence[float]], step: float = 0.02) -> list[Point]:
    """Sample points along a polyline every `step` meters, including segment endpoints."""
    if len(waypoints) < 2:
        raise ValueError("polyline must have at least 2 waypoints")
    pts = [to_point(p) for p in waypoints]
    sampled: list[Point] = []
    for i in range(len(pts) - 1):
        seg = sample_segment(pts[i], pts[i + 1], step=step)
        if i > 0 and seg:
            seg = seg[1:]  # avoid duplicate joint
        sampled.extend(seg)
    return sampled


def polyline_length(waypoints: Sequence[Sequence[float]]) -> float:
    if len(waypoints) < 2:
        raise ValueError("polyline must have at least 2 waypoints")
    pts = [to_point(p) for p in waypoints]
    total = 0.0
    for i in range(len(pts) - 1):
        total += distance(pts[i], pts[i + 1])
    return total


def segment_points_within_bounds(start: Sequence[float], end: Sequence[float], bounds_min: Sequence[float], bounds_max: Sequence[float], step: float = 0.02, tol: float = TOL) -> bool:
    for p in sample_segment(start, end, step=step):
        if not point_in_bounds(p, bounds_min, bounds_max, tol=tol):
            return False
    return True


def segment_max_z(start: Sequence[float], end: Sequence[float]) -> float:
    a = to_point(start)
    b = to_point(end)
    return max(a[2], b[2])


def min_distance_point_to_route(point: Sequence[float], route_waypoints: Sequence[Sequence[float]], step: float = 0.02) -> float:
    """Minimum distance from a point to any sampled point on a route polyline."""
    p = to_point(point)
    sampled = sample_polyline(route_waypoints, step=step)
    best = float("inf")
    for q in sampled:
        best = min(best, distance(p, q))
    return best


def routes_are_distinct(route_a: Sequence[Sequence[float]], route_b: Sequence[Sequence[float]], min_separation_m: float = 1.5, step: float = 0.02) -> bool:
    """Distinct if some point of one route is >= min_separation_m away from every point of the other,
    checked in BOTH directions (assignment rule)."""
    a_pts = sample_polyline(route_a, step=step)
    b_pts = sample_polyline(route_b, step=step)

    def has_far_point(src: list[Point], dst: list[Point]) -> bool:
        # For a source point, nearest distance to dst route is min over dst points.
        # We need existence of any src point whose nearest distance >= min_separation.
        for p in src:
            nearest = float("inf")
            for q in dst:
                d = distance(p, q)
                if d < nearest:
                    nearest = d
                if nearest < min_separation_m:
                    break  # this src point is not far enough
            if nearest >= min_separation_m:
                return True
        return False

    return has_far_point(a_pts, b_pts) and has_far_point(b_pts, a_pts)


def path_min_clearance(waypoints: Sequence[Sequence[float]], obstacles: Iterable[dict], step: float = 0.02) -> float:
    """Minimum clearance from any sampled point/segment on path to any obstacle box.
    Returns +inf when there are no obstacles."""
    obs = list(obstacles)
    if not obs:
        return float("inf")
    pts = [to_point(p) for p in waypoints]
    if len(pts) < 2:
        raise ValueError("waypoints must have at least 2 points")

    min_dist = float("inf")
    # Analytical segment-to-box minimum (accurate) per segment/obstacle.
    for i in range(len(pts) - 1):
        a, b = pts[i], pts[i + 1]
        for ob in obs:
            d = segment_to_box_distance(a, b, ob["min"], ob["max"])
            if d < min_dist:
                min_dist = d

    # Sampling safeguard (covers any numeric edge case and aligns with path checks).
    for p in sample_polyline(pts, step=step):
        for ob in obs:
            d = point_to_box_distance(p, ob["min"], ob["max"])
            if d < min_dist:
                min_dist = d
    return min_dist
