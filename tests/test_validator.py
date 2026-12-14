import json
from pathlib import Path

from tools.route_validator import validate_route
from tools.scene import load_scene


def load_case(name: str):
    root = Path(__file__).resolve().parents[1]
    return load_scene(root / "datasets" / f"{name}.json")


def test_case_a_direct_route_rejected():
    scene = load_case("case_a")
    constraints = {
        "start": scene["start"],
        "goal": scene["goal"],
        "bounds": scene["bounds"],
        "max_altitude": scene["max_altitude"],
        "max_distance": scene["max_distance"],
        "clearance": scene["clearance"],
    }
    res = validate_route([scene["start"], scene["goal"]], constraints, obstacles=scene["obstacles"])
    assert res["valid"] is False
    assert "obstacle_clearance" in res["failed_checks"]


def test_case_a_sample_routes_valid():
    root = Path(__file__).resolve().parents[1]
    sample = json.loads((root / "examples" / "sample_result_case_a.json").read_text(encoding="utf-8"))
    scene = load_case("case_a")
    constraints = {
        "start": scene["start"],
        "goal": scene["goal"],
        "bounds": scene["bounds"],
        "max_altitude": scene["max_altitude"],
        "max_distance": scene["max_distance"],
        "clearance": scene["clearance"],
    }
    for route in sample["routes"]:
        res = validate_route(route["waypoints"], constraints, obstacles=scene["obstacles"])
        assert res["valid"] is True, (route["id"], res["failed_checks"], res["reason"])
        assert res["checks"] == {
            "obstacle_clearance": True,
            "bounds": True,
            "altitude": True,
            "distance": True,
        }


def test_case_b_altitude_violation():
    scene = load_case("case_b")
    constraints = {
        "start": scene["start"],
        "goal": scene["goal"],
        "bounds": scene["bounds"],
        "max_altitude": scene["max_altitude"],  # 4
        "max_distance": scene["max_distance"],
        "clearance": scene["clearance"],
    }
    # goes up to z=5.8, invalid for case B
    route = [[1, 5, 2], [3.2, 5, 5.8], [6.8, 5, 5.8], [9, 5, 2]]
    res = validate_route(route, constraints, obstacles=scene["obstacles"])
    assert res["valid"] is False
    assert "altitude" in res["failed_checks"]


def test_malformed_route_rejected():
    scene = load_case("case_a")
    constraints = {
        "start": scene["start"],
        "goal": scene["goal"],
        "bounds": scene["bounds"],
        "max_altitude": scene["max_altitude"],
        "max_distance": scene["max_distance"],
        "clearance": scene["clearance"],
    }
    res = validate_route([[1, 5, 2]], constraints, obstacles=scene["obstacles"])  # too short
    assert res["valid"] is False
