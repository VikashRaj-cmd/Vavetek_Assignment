from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .geometry import to_point


REQUIRED_SCENE_FIELDS = {
    "id",
    "bounds",
    "start",
    "goal",
    "max_altitude",
    "max_distance",
    "clearance",
    "obstacles",
    "preference",
}


class SceneValidationError(ValueError):
    pass


def _require_fields(data: dict[str, Any], required: set[str], ctx: str) -> None:
    missing = sorted(required - set(data.keys()))
    if missing:
        raise SceneValidationError(f"{ctx} missing required fields: {missing}")


def load_scene(scene_path: str | Path) -> dict[str, Any]:
    path = Path(scene_path)
    if not path.exists():
        raise SceneValidationError(f"Scene file not found: {path}")
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        raise SceneValidationError(f"Invalid JSON in scene file: {e}") from e
    if not isinstance(raw, dict):
        raise SceneValidationError("Scene JSON must be an object")
    return normalize_scene(raw)


def normalize_scene(data: dict[str, Any]) -> dict[str, Any]:
    _require_fields(data, REQUIRED_SCENE_FIELDS, "Scene")

    bounds = data["bounds"]
    if not isinstance(bounds, dict):
        raise SceneValidationError("bounds must be an object with min/max")
    _require_fields(bounds, {"min", "max"}, "bounds")
    bmin = to_point(bounds["min"])
    bmax = to_point(bounds["max"])
    for i in range(3):
        if bmin[i] > bmax[i]:
            raise SceneValidationError("bounds.min must be <= bounds.max on each axis")

    start = to_point(data["start"])
    goal = to_point(data["goal"])
    max_altitude = float(data["max_altitude"])
    max_distance = float(data["max_distance"])
    clearance = float(data["clearance"])
    if max_distance <= 0:
        raise SceneValidationError("max_distance must be > 0")
    if clearance < 0:
        raise SceneValidationError("clearance must be >= 0")
    if max_altitude < bmin[2]:
        raise SceneValidationError("max_altitude cannot be below bounds min z")

    pref = data["preference"]
    if pref not in ("shortest", "clearance"):
        raise SceneValidationError("preference must be 'shortest' or 'clearance'")

    obstacles_raw = data["obstacles"]
    if not isinstance(obstacles_raw, list):
        raise SceneValidationError("obstacles must be a list")
    obstacles: list[dict[str, Any]] = []
    seen_ids: set[str] = set()
    for i, ob in enumerate(obstacles_raw):
        if not isinstance(ob, dict):
            raise SceneValidationError(f"obstacle at index {i} must be an object")
        _require_fields(ob, {"id", "min", "max"}, f"obstacle[{i}]")
        oid = str(ob["id"])
        if not oid:
            raise SceneValidationError("obstacle id must not be empty")
        if oid in seen_ids:
            raise SceneValidationError(f"duplicate obstacle id: {oid}")
        seen_ids.add(oid)
        omin = to_point(ob["min"])
        omax = to_point(ob["max"])
        lo = (min(omin[0], omax[0]), min(omin[1], omax[1]), min(omin[2], omax[2]))
        hi = (max(omin[0], omax[0]), max(omin[1], omax[1]), max(omin[2], omax[2]))
        obstacles.append({"id": oid, "min": list(lo), "max": list(hi)})

    scene = {
        "id": str(data["id"]),
        "bounds": {"min": list(bmin), "max": list(bmax)},
        "start": list(start),
        "goal": list(goal),
        "max_altitude": max_altitude,
        "max_distance": max_distance,
        "clearance": clearance,
        "obstacles": obstacles,
        "preference": pref,
    }
    return scene


def scene_to_constraints(scene: dict[str, Any]) -> dict[str, Any]:
    """Constraints object matching result.schema.json constraints_applied."""
    return {
        "start": list(scene["start"]),
        "goal": list(scene["goal"]),
        "max_altitude": float(scene["max_altitude"]),
        "max_distance": float(scene["max_distance"]),
        "clearance": float(scene["clearance"]),
        "obstacle_ids": [ob["id"] for ob in scene.get("obstacles", [])],
    }
