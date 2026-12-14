from tools.route_generator import generate_candidates
from tools.route_validator import validate_route
from tools.scene import load_scene
from tools.route_ranker import select_distinct_routes
from tools.metrics import compute_route_metrics
from pathlib import Path


def load_case(name: str):
    root = Path(__file__).resolve().parents[1]
    return load_scene(root / "datasets" / f"{name}.json")


def constraints_from_scene(scene):
    return {
        "start": scene["start"],
        "goal": scene["goal"],
        "bounds": scene["bounds"],
        "max_altitude": scene["max_altitude"],
        "max_distance": scene["max_distance"],
        "clearance": scene["clearance"],
        "obstacles": scene["obstacles"],
    }


def test_generator_finds_valid_routes_case_a():
    scene = load_case("case_a")
    constraints = constraints_from_scene(scene)
    candidates = generate_candidates(constraints, strategy="auto", attempt=1, max_candidates=40)
    valid = []
    for i, c in enumerate(candidates):
        vr = validate_route(c["waypoints"], constraints, obstacles=scene["obstacles"])
        if vr["valid"]:
            m = compute_route_metrics(c["waypoints"], scene["obstacles"])
            valid.append({
                "id": f"R{i+1}",
                "waypoints": c["waypoints"],
                "length_m": m["length_m"],
                "min_clearance_m": m["min_clearance_m"],
                "validation": {"status": "valid", "checks": vr["checks"]},
            })
    distinct = select_distinct_routes(valid, preference="shortest", max_routes=3)
    assert len(distinct) >= 3
    assert distinct[0]["rank"] == 1


def test_generator_respects_case_b_altitude():
    scene = load_case("case_b")
    constraints = constraints_from_scene(scene)
    candidates = generate_candidates(constraints, strategy="auto", attempt=1, max_candidates=60)
    valid = []
    for c in candidates:
        vr = validate_route(c["waypoints"], constraints, obstacles=scene["obstacles"])
        if vr["valid"]:
            for wp in c["waypoints"]:
                assert wp[2] <= 4.0 + 1e-6
            m = compute_route_metrics(c["waypoints"], scene["obstacles"])
            valid.append({"id": "x", "waypoints": c["waypoints"], **m, "validation": {"status": "valid"}})
    # Case B should still have feasible routes (side corridor)
    distinct = select_distinct_routes(valid, preference="shortest", max_routes=3)
    assert len(distinct) >= 1
