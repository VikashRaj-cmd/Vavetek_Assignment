from __future__ import annotations

from typing import Any

from tools.geometry import routes_are_distinct
from tools.metrics import compute_route_metrics
from tools.route_generator import generate_candidates
from tools.route_ranker import select_distinct_routes
from tools.route_validator import validate_route


def _route_signature(waypoints: list[list[float]]) -> tuple:
    return tuple(tuple(round(float(x), 6) for x in p) for p in waypoints)


def plan_routes(
    constraints: dict[str, Any],
    preference: str,
    max_attempts: int = 12,
    max_tool_retries: int = 3,
    logger: Any | None = None,
    tool_failures: dict[str, int] | None = None,
) -> dict[str, Any]:
    """Deterministic planning loop (also used as fallback / tool executor).

    - One attempt = one generator call + validation of what it returned.
    - max 12 attempts.
    - tool failure retries max 3 (for generator/validator internal failures simulated by caller).
    Returns dict with routes, rejected_routes, attempts, shortfall info.
    """
    attempts = 0
    valid_routes: list[dict[str, Any]] = []
    rejected_routes: list[dict[str, Any]] = []
    seen_sigs: set[tuple] = set()
    tool_failures = tool_failures or {}

    strategies = [
        "auto",
        "detour_y_plus",
        "detour_y_minus",
        "detour_z_over",
        "corner_detour",
        "gap_scan",
        "corridor_scan",
        "auto",
        "auto",
        "auto",
        "auto",
        "auto",
    ]

    def log(event: str, **data: Any) -> None:
        if logger:
            logger.log(event, **data)

    for attempt_idx in range(1, max_attempts + 1):
        strategy = strategies[(attempt_idx - 1) % len(strategies)]
        # simulated/actual generator failure retry handling
        gen_fail_count = tool_failures.get("generate_routes", 0)
        if gen_fail_count > 0:
            # consume one failure and retry within budget
            tool_failures["generate_routes"] = gen_fail_count - 1
            if logger:
                logger.log("tool_failure", tool="generate_routes", attempt=attempt_idx, remaining_simulated_failures=tool_failures["generate_routes"])
            # retry same logical work, but bounded by max_tool_retries at caller; here count as retry event.
            # We don't increment planning attempt for pure tool-call failure before generation result? Assignment states tool call retry max 3 times.
            # We'll handle actual retries in executor; this branch is for simulation hooks.
            continue

        attempts += 1
        log("tool_call", tool="generate_routes", attempt=attempts, strategy=strategy)
        candidates = generate_candidates(constraints, strategy=strategy, attempt=attempts, max_candidates=60)
        log("tool_result", tool="generate_routes", attempt=attempts, candidate_count=len(candidates))

        if not candidates:
            log("decision", attempt=attempts, action="no_candidates", strategy=strategy)
            continue

        # validate returned candidates (this is part of same attempt)
        log("tool_call", tool="validate_routes", attempt=attempts, candidate_count=len(candidates))
        new_valid = 0
        for i, cand in enumerate(candidates, start=1):
            waypoints = cand["waypoints"]
            sig = _route_signature(waypoints)
            if sig in seen_sigs:
                continue
            seen_sigs.add(sig)
            vr = validate_route(waypoints, constraints, obstacles=constraints.get("obstacles", []))
            if vr["valid"]:
                metrics = compute_route_metrics(waypoints, constraints.get("obstacles", []))
                route = {
                    "id": f"C{attempts}_{i}",
                    "waypoints": [list(p) for p in waypoints],
                    "length_m": metrics["length_m"],
                    "min_clearance_m": metrics["min_clearance_m"],
                    "validation": {
                        "status": "valid",
                        "checks": {
                            "obstacle_clearance": True,
                            "bounds": True,
                            "altitude": True,
                            "distance": True,
                        },
                    },
                    "strategy": cand.get("strategy"),
                }
                valid_routes.append(route)
                new_valid += 1
                log("validation", attempt=attempts, route_temp_id=route["id"], status="valid", length_m=route["length_m"], min_clearance_m=route["min_clearance_m"])
            else:
                rejected_routes.append({
                    "id": f"X{attempts}_{i}",
                    "waypoints": [list(p) for p in waypoints],
                    "failed_checks": vr.get("failed_checks") or ["obstacle_clearance"],
                })
                log("validation", attempt=attempts, route_temp_id=f"X{attempts}_{i}", status="rejected", failed_checks=vr.get("failed_checks"), reason=vr.get("reason"))

        log("tool_result", tool="validate_routes", attempt=attempts, valid_count=new_valid, rejected_count=len(candidates) - new_valid)

        distinct = select_distinct_routes(valid_routes, preference=preference, max_routes=3)
        log("decision", attempt=attempts, action="evaluate", distinct_valid=len(distinct), total_valid=len(valid_routes))
        if len(distinct) >= 3:
            # assign final ids R1..R3
            final = []
            for idx, r in enumerate(distinct, start=1):
                rr = {k: v for k, v in r.items() if k != "strategy"}
                rr["id"] = f"R{idx}"
                final.append(rr)
            return {
                "routes": final,
                "rejected_routes": rejected_routes[:20],
                "attempts": attempts,
                "valid_count": len(valid_routes),
                "distinct_count": len(distinct),
            }

        if attempts >= max_attempts:
            break

    # final selection after budget/loop
    distinct = select_distinct_routes(valid_routes, preference=preference, max_routes=3)
    final = []
    for idx, r in enumerate(distinct, start=1):
        rr = {k: v for k, v in r.items() if k != "strategy"}
        rr["id"] = f"R{idx}"
        final.append(rr)

    return {
        "routes": final,
        "rejected_routes": rejected_routes[:20],
        "attempts": attempts,
        "valid_count": len(valid_routes),
        "distinct_count": len(distinct),
    }


def detect_proven_infeasibility(constraints: dict[str, Any]) -> dict[str, str] | None:
    """Return shortfall dict when infeasibility can be justified deterministically."""
    start = constraints["start"]
    goal = constraints["goal"]
    bounds = constraints["bounds"]
    bmin, bmax = bounds["min"], bounds["max"]
    clearance = float(constraints["clearance"])
    max_altitude = float(constraints["max_altitude"])
    max_distance = float(constraints["max_distance"])
    obstacles = constraints.get("obstacles", [])

    def in_bounds(p):
        return (bmin[0] <= p[0] <= bmax[0] and bmin[1] <= p[1] <= bmax[1] and bmin[2] <= p[2] <= bmax[2])

    # start/goal invalid
    if not in_bounds(start) or not in_bounds(goal):
        return {"kind": "proven", "code": "START_OR_GOAL_INVALID", "reason": "Start or goal is outside the allowed bounds."}
    if start[2] > max_altitude + 1e-6 or goal[2] > max_altitude + 1e-6:
        return {"kind": "proven", "code": "START_OR_GOAL_INVALID", "reason": "Start or goal is above the maximum altitude."}

    # obstacle/clearance violation at endpoints
    from tools.geometry import point_to_box_distance
    for ob in obstacles:
        if point_to_box_distance(start, ob["min"], ob["max"]) < clearance - 1e-6:
            return {"kind": "proven", "code": "START_OR_GOAL_INVALID", "reason": f"Start violates clearance from obstacle {ob.get('id','?')}."}
        if point_to_box_distance(goal, ob["min"], ob["max"]) < clearance - 1e-6:
            return {"kind": "proven", "code": "START_OR_GOAL_INVALID", "reason": f"Goal violates clearance from obstacle {ob.get('id','?')}."}

    # direct straight-line distance already exceeds max distance
    from tools.geometry import distance
    if distance(start, goal) > max_distance + 1e-6:
        return {"kind": "proven", "code": "DISTANCE_LIMIT", "reason": f"Straight-line distance {distance(start, goal):.3f} m exceeds max_distance {max_distance:.3f} m."}

    # Full-wall style blockage: an inflated obstacle spans full y and full z of allowed space and separates start/goal in x.
    for ob in obstacles:
        omin, omax = ob["min"], ob["max"]
        inf_min = [omin[0] - clearance, omin[1] - clearance, omin[2] - clearance]
        inf_max = [omax[0] + clearance, omax[1] + clearance, omax[2] + clearance]
        covers_y = inf_min[1] <= bmin[1] + 1e-6 and inf_max[1] >= bmax[1] - 1e-6
        covers_z = inf_min[2] <= bmin[2] + 1e-6 and inf_max[2] >= min(bmax[2], max_altitude) - 1e-6
        separates_x = min(start[0], goal[0]) < inf_min[0] + 1e-6 and max(start[0], goal[0]) > inf_max[0] - 1e-6
        if covers_y and covers_z and separates_x:
            return {
                "kind": "proven",
                "code": "WALL_SEPARATES_START_GOAL",
                "reason": f"Obstacle {ob.get('id','?')} inflated by clearance blocks the full allowed cross-section between start and goal.",
            }

    return None
