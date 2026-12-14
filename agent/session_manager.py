from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from tools.scene import load_scene


DEFAULT_SESSION = {
    "version": 1,
    "scene_path": None,
    "scene_id": None,
    "constraints": None,
    "history": [],
}


def load_session(session_path: str | Path | None) -> dict[str, Any]:
    if not session_path:
        return json.loads(json.dumps(DEFAULT_SESSION))
    path = Path(session_path)
    if not path.exists():
        return json.loads(json.dumps(DEFAULT_SESSION))
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        raise ValueError(f"Invalid session JSON: {e}") from e
    if not isinstance(data, dict):
        raise ValueError("Session file must contain a JSON object")
    # minimal normalization
    base = json.loads(json.dumps(DEFAULT_SESSION))
    base.update(data)
    if not isinstance(base.get("history"), list):
        base["history"] = []
    return base


def save_session(session_path: str | Path | None, session: dict[str, Any]) -> None:
    if not session_path:
        return
    path = Path(session_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(session, indent=2), encoding="utf-8")


def constraints_from_scene(scene: dict[str, Any], scene_path: str | None = None) -> dict[str, Any]:
    return {
        "scene_id": scene["id"],
        "scene_path": str(scene_path) if scene_path else None,
        "start": list(scene["start"]),
        "goal": list(scene["goal"]),
        "bounds": {"min": list(scene["bounds"]["min"]), "max": list(scene["bounds"]["max"])},
        "max_altitude": float(scene["max_altitude"]),
        "max_distance": float(scene["max_distance"]),
        "clearance": float(scene["clearance"]),
        "obstacles": [dict(o) for o in scene.get("obstacles", [])],
        "preference": scene.get("preference", "shortest"),
    }


def _resolve_case_reference(request: str, current_scene_path: str | None) -> str | None:
    """Resolve phrases like 'case B' / 'case_b' to a scene json path in same folder as current scene."""
    m = re.search(r"\bcase[_\s-]*([A-Za-z0-9]+)\b", request, flags=re.IGNORECASE)
    if not m:
        return None
    token = m.group(1).lower()
    if not current_scene_path:
        return None
    base = Path(current_scene_path).parent
    # common names
    candidates = [
        base / f"case_{token}.json",
        base / f"case{token}.json",
        base / f"{token}.json",
    ]
    for c in candidates:
        if c.exists():
            return str(c)
    # if token itself looks like a filename
    return None


def extract_request_updates(request: str, current_scene_path: str | None = None) -> dict[str, Any]:
    """Deterministic extraction of constraint updates from natural language request.
    Only returns fields explicitly requested/mentioned.
    """
    updates: dict[str, Any] = {}
    text = request.strip()
    lower = text.lower()

    # preference
    if re.search(r"\bgreatest\s+clearance\b|\bmax(?:imum)?\s+clearance\b|\bsafest\b", lower):
        updates["preference"] = "clearance"
    elif re.search(r"\bshortest\b|\bminimum\s+distance\b|\bmin\s+distance\b", lower):
        updates["preference"] = "shortest"

    # altitude
    m = re.search(r"\b(?:limit|set|change|use)?\s*(?:max(?:imum)?\s+)?altitude\s*(?:to|=|:)?\s*(-?\d+(?:\.\d+)?)\s*m?\b", lower)
    if m:
        updates["max_altitude"] = float(m.group(1))

    # max distance
    m = re.search(r"\b(?:max(?:imum)?\s+distance|distance\s+limit)\s*(?:to|=|:)?\s*(-?\d+(?:\.\d+)?)\s*m?\b", lower)
    if m:
        updates["max_distance"] = float(m.group(1))

    # clearance
    m = re.search(r"\b(?:clearance)\s*(?:to|=|:)?\s*(-?\d+(?:\.\d+)?)\s*m?\b", lower)
    if m:
        updates["clearance"] = float(m.group(1))

    # obstacle set from case reference
    case_path = _resolve_case_reference(text, current_scene_path)
    if case_path and re.search(r"\bobstacles?\b|\bcase\b", lower):
        scene = load_scene(case_path)
        updates["obstacles"] = [dict(o) for o in scene.get("obstacles", [])]
        updates["scene_ref_id"] = scene.get("id")
        updates["scene_ref_path"] = case_path
        # if request says "use case B" as scene switch and no explicit other fields, keep as obstacle/source ref.
        # also allow switching full scene when request clearly asks for case? We'll only take obstacles by default.

    # full scene switch if user explicitly says "use case X" and also gives no current constraints? handled by caller.

    return updates


def merge_constraints(base: dict[str, Any], updates: dict[str, Any]) -> dict[str, Any]:
    merged = json.loads(json.dumps(base))  # deep copy
    for key in ["start", "goal", "bounds", "max_altitude", "max_distance", "clearance", "obstacles", "preference", "scene_id", "scene_path"]:
        if key in updates and updates[key] is not None:
            merged[key] = updates[key]
    # keep obstacles as list of dicts with id/min/max
    if "obstacles" in merged:
        merged["obstacles"] = [dict(o) for o in merged["obstacles"]]
    return merged


def apply_request_to_session(session: dict[str, Any], scene: dict[str, Any], scene_path: str, request: str) -> dict[str, Any]:
    """Return updated session constraints for this request.

    Rules:
    - If session has constraints, keep them and apply only requested changes.
    - If no session constraints, initialize from provided scene.
    - "Case B" resolves relative to --scene folder.
    """
    has_existing = isinstance(session.get("constraints"), dict)
    if has_existing:
        base = session["constraints"]
        # ensure scene_path known for case resolution
        base_scene_path = base.get("scene_path") or session.get("scene_path") or scene_path
        updates = extract_request_updates(request, current_scene_path=base_scene_path)
        merged = merge_constraints(base, updates)
        # if case ref loaded obstacles, keep scene_id as original session scene? No - scene_id should reflect active scene context.
        # Assignment says "Use case B obstacles..." while session started from A. Result scene_id is a bit contextual;
        # but safer to keep current loaded scene id unless full switch. We'll store source ref.
        if "scene_ref_path" in updates:
            merged["source_scene_ref"] = updates.get("scene_ref_id")
    else:
        merged = constraints_from_scene(scene, scene_path=scene_path)
        # also apply explicit request updates (e.g. "recommend shortest" already matches but harmless)
        base_scene_path = scene_path
        updates = extract_request_updates(request, current_scene_path=base_scene_path)
        # don't overwrite scene obstacles/start/goal unless explicitly referenced
        for k, v in updates.items():
            if k in ("preference", "max_altitude", "max_distance", "clearance", "obstacles"):
                merged[k] = v
            if k == "scene_ref_id":
                merged["source_scene_ref"] = v

    merged["scene_path"] = str(scene_path)
    # scene_id for result should be the CLI scene's id unless explicitly switched; but assignment examples keep A/B context.
    # We'll keep merged scene_id as provided scene id by default.
    merged["scene_id"] = scene.get("id", merged.get("scene_id"))
    return merged
