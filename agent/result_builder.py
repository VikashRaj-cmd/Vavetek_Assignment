from __future__ import annotations

from typing import Any


def _constraints_applied(constraints: dict[str, Any]) -> dict[str, Any]:
    return {
        "start": list(constraints["start"]),
        "goal": list(constraints["goal"]),
        "max_altitude": float(constraints["max_altitude"]),
        "max_distance": float(constraints["max_distance"]),
        "clearance": float(constraints["clearance"]),
        "obstacle_ids": [str(o.get("id")) for o in constraints.get("obstacles", [])],
    }


def _format_metrics(routes: list[dict[str, Any]]) -> str:
    parts = []
    for r in routes:
        parts.append(f"{r['id']}: length={r['length_m']:.3f} m, min_clearance={r['min_clearance_m']:.3f} m")
    return "; ".join(parts)


def build_result(
    *,
    scene_id: str,
    request: str,
    preference: str,
    constraints: dict[str, Any] | None,
    routes: list[dict[str, Any]],
    rejected_routes: list[dict[str, Any]],
    attempts: int,
    max_attempts: int = 12,
    status_override: str | None = None,
    shortfall: dict[str, Any] | None = None,
    error: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Build schema-compliant result object."""
    result: dict[str, Any] = {
        "schema_version": "1.0",
        "scene_id": str(scene_id),
        "request": request,
        "status": "error",
        "preference": preference,
        "constraints_applied": _constraints_applied(constraints) if constraints else None,
        "routes": routes,
        "recommended_route_id": routes[0]["id"] if routes else None,
        "rejected_routes": rejected_routes,
        "attempts": int(attempts),
        "max_attempts": int(max_attempts),
        "explanation": "",
    }

    if error is not None or status_override == "error":
        result["status"] = "error"
        result["routes"] = []
        result["recommended_route_id"] = None
        result["preference"] = None if preference not in ("shortest", "clearance") else preference
        result["constraints_applied"] = _constraints_applied(constraints) if constraints else None
        err = error or {"code": "OTHER", "message": "Unknown error"}
        result["error"] = {"code": err.get("code", "OTHER"), "message": err.get("message", "Unknown error")}
        result["explanation"] = f"Error ({result['error']['code']}): {result['error']['message']}"
        # schema allows preference null only in error? preference enum includes null; but allOf says else requires preference shortest/clearance when not error.
        # For error, keep preference as provided or shortest.
        if result["preference"] not in ("shortest", "clearance", None):
            result["preference"] = None
        return result

    # non-error statuses must have constraints object and valid preference
    if preference not in ("shortest", "clearance"):
        preference = "shortest"
    result["preference"] = preference
    result["constraints_applied"] = _constraints_applied(constraints or {})

    if status_override == "infeasible":
        result["status"] = "infeasible"
        result["routes"] = []
        result["recommended_route_id"] = None
        result["shortfall"] = shortfall or {
            "kind": "proven",
            "code": "OTHER",
            "reason": "No feasible route exists for the given constraints.",
        }
        result["explanation"] = (
            f"Infeasible: {result['shortfall']['reason']} "
            f"(kind={result['shortfall']['kind']}, code={result['shortfall']['code']}, attempts={attempts}/{max_attempts})."
        )
        return result

    if status_override == "not_found":
        result["status"] = "not_found"
        result["routes"] = []
        result["recommended_route_id"] = None
        result["shortfall"] = shortfall or {
            "kind": "budget_exhausted",
            "code": "SEARCH_BUDGET_EXHAUSTED",
            "reason": "No valid route found within the planning attempt budget.",
        }
        result["explanation"] = (
            f"Not found: {result['shortfall']['reason']} "
            f"(kind={result['shortfall']['kind']}, code={result['shortfall']['code']}, attempts={attempts}/{max_attempts})."
        )
        return result

    if len(routes) >= 3:
        result["status"] = "ok"
        result["routes"] = routes[:3]
        result["recommended_route_id"] = result["routes"][0]["id"]
        metric_summary = _format_metrics(result["routes"])
        result["explanation"] = (
            f"Recommended {result['recommended_route_id']} based on {preference} preference. "
            f"Found 3 distinct valid routes ({metric_summary}). Attempts used: {attempts}/{max_attempts}."
        )
        return result

    if len(routes) >= 1:
        result["status"] = "partial"
        result["routes"] = routes[:2]
        result["recommended_route_id"] = result["routes"][0]["id"]
        result["shortfall"] = shortfall or {
            "kind": "budget_exhausted",
            "code": "SEARCH_BUDGET_EXHAUSTED",
            "reason": f"Only {len(result['routes'])} distinct valid route(s) found within the attempt budget.",
        }
        metric_summary = _format_metrics(result["routes"])
        result["explanation"] = (
            f"Partial result: recommended {result['recommended_route_id']} based on {preference} preference. "
            f"Found {len(result['routes'])} distinct valid route(s) ({metric_summary}). "
            f"Shortfall: {result['shortfall']['reason']} (kind={result['shortfall']['kind']}, code={result['shortfall']['code']}). "
            f"Attempts used: {attempts}/{max_attempts}."
        )
        return result

    # no routes, not proven infeasible
    result["status"] = "not_found"
    result["routes"] = []
    result["recommended_route_id"] = None
    result["shortfall"] = shortfall or {
        "kind": "budget_exhausted",
        "code": "SEARCH_BUDGET_EXHAUSTED",
        "reason": "No valid route found after exhausting planning attempts.",
    }
    result["explanation"] = (
        f"Not found: {result['shortfall']['reason']} "
        f"(kind={result['shortfall']['kind']}, code={result['shortfall']['code']}, attempts={attempts}/{max_attempts})."
    )
    return result
