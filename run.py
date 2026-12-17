"""run.py — Autonomous 3D Navigation AI Agent entry point.

Usage:
    python run.py --scene datasets/case_a.json \
                  --request "Find three routes and recommend the shortest." \
                  --out results/result_A.json \
                  [--session session.json]

Exit code 0 whenever a result file is written (including infeasible/error).
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

# Load .env if present (before any other imports that read env vars)
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass


def _log_path() -> Path:
    ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    logs_dir = Path("logs")
    logs_dir.mkdir(exist_ok=True)
    return logs_dir / f"run_{ts}.jsonl"


def main() -> int:
    parser = argparse.ArgumentParser(description="Autonomous 3D Navigation AI Agent")
    parser.add_argument("--scene", required=True, help="Path to scene JSON file")
    parser.add_argument("--request", required=True, help="Natural-language navigation request")
    parser.add_argument("--out", required=True, help="Output result JSON path")
    parser.add_argument("--session", default=None, help="Session JSON path (optional)")
    args = parser.parse_args()

    from agent.logger import JsonlLogger
    from agent.result_builder import build_result
    from agent.session_manager import (
        apply_request_to_session,
        load_session,
        save_session,
    )
    from tools.scene import SceneValidationError, load_scene

    logger = JsonlLogger(_log_path())
    logger.log("agent_start", scene=args.scene, out=args.out, session=args.session,
               provider=os.environ.get("LLM_PROVIDER", "openai_compatible"))

    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    def write_result(result: dict) -> int:
        out_path.write_text(json.dumps(result, indent=2), encoding="utf-8")
        logger.log("result_written", path=str(out_path), status=result.get("status"))
        return 0

    # --- Load scene ---
    try:
        scene = load_scene(args.scene)
    except SceneValidationError as e:
        logger.log("error", code="MALFORMED_INPUT", message=str(e))
        result = build_result(
            scene_id="unknown", request=args.request, preference="shortest",
            constraints=None, routes=[], rejected_routes=[], attempts=0,
            status_override="error",
            error={"code": "MALFORMED_INPUT", "message": str(e)},
        )
        return write_result(result)
    except Exception as e:
        logger.log("error", code="MALFORMED_INPUT", message=str(e))
        result = build_result(
            scene_id="unknown", request=args.request, preference="shortest",
            constraints=None, routes=[], rejected_routes=[], attempts=0,
            status_override="error",
            error={"code": "MALFORMED_INPUT", "message": f"Failed to load scene: {e}"},
        )
        return write_result(result)

    # --- Load / update session ---
    try:
        session = load_session(args.session)
    except ValueError as e:
        logger.log("error", code="MALFORMED_INPUT", message=str(e))
        result = build_result(
            scene_id=scene["id"], request=args.request, preference="shortest",
            constraints=None, routes=[], rejected_routes=[], attempts=0,
            status_override="error",
            error={"code": "MALFORMED_INPUT", "message": f"Invalid session file: {e}"},
        )
        return write_result(result)

    constraints = apply_request_to_session(session, scene, args.scene, args.request)
    preference = constraints.get("preference", "shortest")
    logger.log("constraints_applied", constraints={k: v for k, v in constraints.items()
                                                    if k != "scene_path"})

    # --- Run agent ---
    from agent.llm_agent import run_agent

    try:
        agent_result = run_agent(
            constraints=constraints,
            request=args.request,
            preference=preference,
            logger=logger,
            max_attempts=12,
        )
    except Exception as e:
        logger.log("error", code="LLM_FAILURE", message=str(e))
        result = build_result(
            scene_id=scene["id"], request=args.request, preference=preference,
            constraints=constraints, routes=[], rejected_routes=[], attempts=0,
            status_override="error",
            error={"code": "LLM_FAILURE", "message": str(e)},
        )
        return write_result(result)

    routes = agent_result.get("routes", [])
    rejected_routes = agent_result.get("rejected_routes", [])
    attempts = agent_result.get("attempts", 0)
    infeasibility = agent_result.get("infeasibility")

    # --- Build result ---
    if infeasibility:
        result = build_result(
            scene_id=scene["id"], request=args.request, preference=preference,
            constraints=constraints, routes=[], rejected_routes=rejected_routes,
            attempts=attempts, status_override="infeasible",
            shortfall={
                "kind": "proven",
                "code": infeasibility.get("code", "OTHER"),
                "reason": infeasibility.get("reason", "No feasible route exists."),
            },
        )
    else:
        result = build_result(
            scene_id=scene["id"], request=args.request, preference=preference,
            constraints=constraints, routes=routes, rejected_routes=rejected_routes,
            attempts=attempts,
        )

    # --- Save session ---
    session["constraints"] = constraints
    session["scene_path"] = args.scene
    session["scene_id"] = scene["id"]
    session.setdefault("history", []).append({
        "request": args.request,
        "status": result.get("status"),
        "out": args.out,
    })
    save_session(args.session, session)
    logger.log("session_saved", path=args.session)

    return write_result(result)


if __name__ == "__main__":
    sys.exit(main())
