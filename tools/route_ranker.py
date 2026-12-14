from __future__ import annotations

from typing import Any

from .geometry import routes_are_distinct


def _normalize_wp(wp: list[float]) -> list[float]:
    return [round(float(x) + 1e-12, 6) for x in wp]


def _route_key_lex(route: dict[str, Any]) -> tuple:
    return tuple(tuple(_normalize_wp(p)) for p in route["waypoints"])


def sort_routes(routes: list[dict[str, Any]], preference: str) -> list[dict[str, Any]]:
    """Sort valid routes per assignment rules."""
    if preference not in ("shortest", "clearance"):
        raise ValueError("preference must be 'shortest' or 'clearance'")

    def key(r: dict[str, Any]):
        length = float(r["length_m"])
        clearance = float(r["min_clearance_m"])
        nwp = len(r["waypoints"])
        lex = _route_key_lex(r)
        # Primary values within 0.001 m are a tie.
        if preference == "shortest":
            # ascending length, then descending clearance
            length_bucket = round(length / 0.001) * 0.001
            # Use tuple with transformed clearance for tie handling by rounding buckets.
            # We'll do custom cmp-like sort via stable python sort key by buckets.
            return (round(length, 3), -round(clearance, 3), nwp, lex)
        else:
            return (-round(clearance, 3), round(length, 3), nwp, lex)

    # But assignment says: primary values within 0.001m are a tie: then other metric...
    # Python sort is stable; we implement explicit comparator-like ordering by buckets.
    def cmp_key(r: dict[str, Any]):
        length = round(float(r["length_m"]) + 1e-12, 3)
        clearance = round(float(r["min_clearance_m"]) + 1e-12, 3)
        nwp = len(r["waypoints"])
        lex = _route_key_lex(r)
        # Quantize for tie detection at 0.001m
        lq = int(round(length * 1000))
        cq = int(round(clearance * 1000))
        if preference == "shortest":
            return (lq, -cq, nwp, lex)
        return (-cq, lq, nwp, lex)

    return sorted(routes, key=cmp_key)


def select_distinct_routes(valid_routes: list[dict[str, Any]], preference: str, max_routes: int = 3, min_separation_m: float = 1.5, step: float = 0.02) -> list[dict[str, Any]]:
    """Sort and pick up to max_routes routes that are pairwise distinct by the 1.5m rule."""
    ranked = sort_routes(valid_routes, preference)
    selected: list[dict[str, Any]] = []
    for r in ranked:
        if len(selected) >= max_routes:
            break
        if all(routes_are_distinct(r["waypoints"], s["waypoints"], min_separation_m=min_separation_m, step=step) for s in selected):
            selected.append(r)
    # assign ranks
    out = []
    for i, r in enumerate(selected, start=1):
        rr = dict(r)
        rr["rank"] = i
        out.append(rr)
    return out
