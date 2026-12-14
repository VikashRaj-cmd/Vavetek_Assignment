from pathlib import Path

from agent.session_manager import apply_request_to_session, constraints_from_scene, load_session
from tools.scene import load_scene


ROOT = Path(__file__).resolve().parents[1]


def test_session_applies_case_b_obstacles_and_altitude_only():
    scene_a = load_scene(ROOT / "datasets" / "case_a.json")
    session = {"version": 1, "scene_path": str(ROOT / "datasets" / "case_a.json"), "scene_id": "A", "constraints": constraints_from_scene(scene_a, str(ROOT / "datasets" / "case_a.json")), "history": []}

    req = "Use case B obstacles and limit altitude to 4 m."
    merged = apply_request_to_session(session, scene_a, str(ROOT / "datasets" / "case_a.json"), req)

    assert merged["start"] == [1.0, 5.0, 2.0]
    assert merged["goal"] == [9.0, 5.0, 2.0]
    assert merged["max_altitude"] == 4.0
    assert merged["max_distance"] == 30.0
    assert merged["clearance"] == 0.5
    assert merged["preference"] == "shortest"  # retained
    assert [o["id"] for o in merged["obstacles"]] == ["O1", "O2"]


def test_session_updates_preference_only():
    scene_a = load_scene(ROOT / "datasets" / "case_a.json")
    session = {"version": 1, "constraints": constraints_from_scene(scene_a, str(ROOT / "datasets" / "case_a.json")), "history": []}
    # simulate after case B update
    session["constraints"]["max_altitude"] = 4.0
    session["constraints"]["obstacles"] = load_scene(ROOT / "datasets" / "case_b.json")["obstacles"]

    merged = apply_request_to_session(session, scene_a, str(ROOT / "datasets" / "case_a.json"), "Now find the route with the greatest clearance among the feasible routes.")
    assert merged["preference"] == "clearance"
    assert merged["max_altitude"] == 4.0
    assert [o["id"] for o in merged["obstacles"]] == ["O1", "O2"]
    assert merged["max_distance"] == 30.0
    assert merged["clearance"] == 0.5
