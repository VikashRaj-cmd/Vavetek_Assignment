"""LLM agent with tool-calling loop.

Provider selection via LLM_PROVIDER env var:
  openai_compatible  — uses LLM_BASE_URL, LLM_MODEL, LLM_API_KEY
  ollama             — uses LLM_BASE_URL (default http://localhost:11434), LLM_MODEL
  stub               — offline deterministic stub (no network, for tests)
"""
from __future__ import annotations

import json
import os
from typing import Any

from agent.planner import detect_proven_infeasibility, plan_routes
from agent.prompts import SYSTEM_PROMPT
from tools.route_ranker import select_distinct_routes

# ---------------------------------------------------------------------------
# Tool schemas (sent to LLM as function definitions)
# ---------------------------------------------------------------------------

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "check_infeasibility",
            "description": "Check whether the scene is provably infeasible before spending attempts.",
            "parameters": {"type": "object", "properties": {}, "required": []},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "generate_routes",
            "description": "Generate candidate routes using a named strategy.",
            "parameters": {
                "type": "object",
                "properties": {
                    "strategy": {
                        "type": "string",
                        "enum": ["auto", "detour_y_plus", "detour_y_minus", "detour_z_over",
                                 "corner_detour", "gap_scan", "corridor_scan"],
                        "description": "Route generation strategy.",
                    }
                },
                "required": ["strategy"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "validate_routes",
            "description": "Validate a list of candidate waypoint lists against all constraints.",
            "parameters": {
                "type": "object",
                "properties": {
                    "candidates": {
                        "type": "array",
                        "items": {"type": "object"},
                        "description": "List of candidate route objects from generate_routes.",
                    }
                },
                "required": ["candidates"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "rank_routes",
            "description": "Rank valid routes by preference and return up to 3 distinct ones.",
            "parameters": {
                "type": "object",
                "properties": {
                    "valid_routes": {
                        "type": "array",
                        "items": {"type": "object"},
                        "description": "All valid route objects collected so far.",
                    }
                },
                "required": ["valid_routes"],
            },
        },
    },
]

# ---------------------------------------------------------------------------
# Tool executor (deterministic Python — LLM never computes routes/metrics)
# ---------------------------------------------------------------------------

def _execute_tool(name: str, args: dict[str, Any], constraints: dict[str, Any],
                  preference: str, logger: Any) -> Any:
    from tools.metrics import compute_route_metrics
    from tools.route_generator import generate_candidates
    from tools.route_validator import validate_route

    if name == "check_infeasibility":
        result = detect_proven_infeasibility(constraints)
        if logger:
            logger.log("tool_call", tool="check_infeasibility", result=result is not None)
        return result  # None = feasible, dict = infeasible info

    if name == "generate_routes":
        strategy = args.get("strategy", "auto")
        candidates = generate_candidates(constraints, strategy=strategy, max_candidates=60)
        if logger:
            logger.log("tool_call", tool="generate_routes", strategy=strategy,
                       candidate_count=len(candidates))
        return candidates

    if name == "validate_routes":
        candidates = args.get("candidates", [])
        valid, rejected = [], []
        for i, cand in enumerate(candidates, start=1):
            wps = cand.get("waypoints", [])
            vr = validate_route(wps, constraints, obstacles=constraints.get("obstacles", []))
            if vr["valid"]:
                metrics = compute_route_metrics(wps, constraints.get("obstacles", []))
                valid.append({
                    "id": f"T{i}",
                    "waypoints": [list(p) for p in wps],
                    "length_m": metrics["length_m"],
                    "min_clearance_m": metrics["min_clearance_m"],
                    "validation": {
                        "status": "valid",
                        "checks": {"obstacle_clearance": True, "bounds": True,
                                   "altitude": True, "distance": True},
                    },
                    "strategy": cand.get("strategy"),
                })
                if logger:
                    logger.log("validation", route_id=f"T{i}", status="valid",
                               length_m=metrics["length_m"],
                               min_clearance_m=metrics["min_clearance_m"])
            else:
                rejected.append({
                    "id": f"X{i}",
                    "waypoints": [list(p) for p in wps],
                    "failed_checks": vr.get("failed_checks") or ["obstacle_clearance"],
                })
                if logger:
                    logger.log("validation", route_id=f"X{i}", status="rejected",
                               failed_checks=vr.get("failed_checks"))
        return {"valid": valid, "rejected": rejected}

    if name == "rank_routes":
        valid_routes = args.get("valid_routes", [])
        ranked = select_distinct_routes(valid_routes, preference=preference, max_routes=3)
        final = []
        for idx, r in enumerate(ranked, start=1):
            rr = {k: v for k, v in r.items() if k != "strategy"}
            rr["id"] = f"R{idx}"
            rr["rank"] = idx
            final.append(rr)
        if logger:
            logger.log("tool_call", tool="rank_routes", distinct_count=len(final))
        return final

    raise ValueError(f"Unknown tool: {name}")


# ---------------------------------------------------------------------------
# Real LLM client (OpenAI-compatible)
# ---------------------------------------------------------------------------

def _get_openai_client():
    try:
        from openai import OpenAI
    except ImportError as e:
        raise ImportError("openai package required: pip install openai") from e
    provider = os.environ.get("LLM_PROVIDER", "openai_compatible").lower()
    if provider == "ollama":
        base_url = os.environ.get("LLM_BASE_URL", "http://localhost:11434/v1")
        api_key = os.environ.get("LLM_API_KEY", "ollama")
    else:
        base_url = os.environ.get("LLM_BASE_URL", "https://api.openai.com/v1")
        api_key = os.environ.get("LLM_API_KEY", "")
    return OpenAI(base_url=base_url, api_key=api_key or "no-key")


def _model_name() -> str:
    return os.environ.get("LLM_MODEL", "gpt-4o-mini")


# ---------------------------------------------------------------------------
# Main agent entry point
# ---------------------------------------------------------------------------

def run_agent(
    constraints: dict[str, Any],
    request: str,
    preference: str,
    logger: Any = None,
    max_attempts: int = 12,
    max_tool_retries: int = 3,
) -> dict[str, Any]:
    """Run the LLM agent loop. Returns planning result dict."""
    provider = os.environ.get("LLM_PROVIDER", "openai_compatible").lower()

    if provider == "stub":
        return _run_stub_agent(constraints, request, preference, logger, max_attempts)
    return _run_llm_agent(constraints, request, preference, logger, max_attempts, max_tool_retries)


def _run_stub_agent(constraints, request, preference, logger, max_attempts):
    """Offline stub: drives the tool loop deterministically."""
    valid_routes: list[dict] = []
    rejected_routes: list[dict] = []
    attempts = 0
    infeasibility_result = None
    final_ranked: list[dict] = []

    STRATEGY_SEQ = [
        "auto", "detour_y_plus", "detour_y_minus", "detour_z_over",
        "corner_detour", "gap_scan", "corridor_scan",
        "auto", "auto", "auto", "auto", "auto",
    ]

    if logger:
        logger.log("tool_call", tool="check_infeasibility")
    infeasibility_result = _execute_tool("check_infeasibility", {}, constraints, preference, logger)
    if infeasibility_result:
        return {"routes": [], "rejected_routes": [], "attempts": 0,
                "infeasibility": infeasibility_result}

    while attempts < max_attempts and len(valid_routes) < 3:
        strategy = STRATEGY_SEQ[min(attempts, len(STRATEGY_SEQ) - 1)]
        attempts += 1

        if logger:
            logger.log("tool_call", tool="generate_routes", strategy=strategy, attempt=attempts)
        candidates = _execute_tool("generate_routes", {"strategy": strategy},
                                   constraints, preference, logger)

        if not candidates:
            continue

        val_result = _execute_tool("validate_routes", {"candidates": candidates},
                                   constraints, preference, logger)
        valid_routes.extend(val_result.get("valid", []))
        rejected_routes.extend(val_result.get("rejected", []))

        if logger:
            logger.log("decision", attempt=attempts,
                       distinct_valid=len(valid_routes), strategy=strategy)

    final_ranked = _execute_tool("rank_routes", {"valid_routes": valid_routes},
                                 constraints, preference, logger)

    return {
        "routes": final_ranked,
        "rejected_routes": rejected_routes[:20],
        "attempts": attempts,
        "infeasibility": None,
    }


def _run_llm_agent(constraints, request, preference, logger, max_attempts, max_tool_retries):
    """Real LLM tool-calling loop."""
    client = _get_openai_client()
    model = _model_name()

    context_msg = (
        f"Scene constraints: {json.dumps({k: v for k, v in constraints.items() if k != 'scene_path'})}\n"
        f"Preference: {preference}\n"
        f"Request: {request}"
    )
    messages: list[dict] = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": context_msg},
    ]

    valid_routes: list[dict] = []
    rejected_routes: list[dict] = []
    attempts = 0
    infeasibility_result = None
    final_ranked: list[dict] = []

    tool_retry_counts: dict[str, int] = {}

    while attempts <= max_attempts:
        try:
            response = client.chat.completions.create(
                model=model,
                messages=messages,
                tools=TOOLS,
                tool_choice="auto",
            )
        except Exception as e:
            if logger:
                logger.log("llm_error", error=str(e))
            raise RuntimeError(f"LLM call failed: {e}") from e

        msg = response.choices[0].message

        # No tool call → LLM is done
        if not msg.tool_calls:
            if logger:
                logger.log("llm_done", content=msg.content)
            break

        messages.append({"role": "assistant", "content": msg.content,
                         "tool_calls": [tc.model_dump() for tc in msg.tool_calls]})

        for tc in msg.tool_calls:
            tool_name = tc.function.name
            try:
                tool_args = json.loads(tc.function.arguments or "{}")
            except json.JSONDecodeError:
                tool_args = {}

            if tool_name == "generate_routes":
                attempts += 1
                if attempts > max_attempts:
                    messages.append({
                        "role": "tool", "tool_call_id": tc.id,
                        "content": json.dumps({"error": "attempt_limit_reached"}),
                    })
                    continue

            retry_key = f"{tc.id}"
            retries = tool_retry_counts.get(retry_key, 0)

            try:
                if logger:
                    logger.log("tool_call", tool=tool_name,
                               arguments={k: v for k, v in tool_args.items()
                                          if k != "candidates"})
                result = _execute_tool(tool_name, tool_args, constraints, preference, logger)
            except Exception as e:
                if retries < max_tool_retries:
                    tool_retry_counts[retry_key] = retries + 1
                    if logger:
                        logger.log("tool_retry", tool=tool_name, attempt=retries + 1, error=str(e))
                    messages.append({
                        "role": "tool", "tool_call_id": tc.id,
                        "content": json.dumps({"error": str(e), "retry": retries + 1}),
                    })
                    continue
                messages.append({
                    "role": "tool", "tool_call_id": tc.id,
                    "content": json.dumps({"error": str(e), "fatal": True}),
                })
                continue

            # Handle special results
            if tool_name == "check_infeasibility" and result is not None:
                infeasibility_result = result
                messages.append({
                    "role": "tool", "tool_call_id": tc.id,
                    "content": json.dumps(result),
                })
                break

            if tool_name == "validate_routes":
                valid_routes.extend(result.get("valid", []))
                rejected_routes.extend(result.get("rejected", []))

            if tool_name == "rank_routes":
                final_ranked = result

            messages.append({
                "role": "tool", "tool_call_id": tc.id,
                "content": json.dumps(result, default=str),
            })

        if infeasibility_result:
            break

    if not final_ranked and valid_routes:
        final_ranked = _execute_tool("rank_routes", {"valid_routes": valid_routes},
                                     constraints, preference, logger)

    return {
        "routes": final_ranked,
        "rejected_routes": rejected_routes[:20],
        "attempts": attempts,
        "infeasibility": infeasibility_result,
    }
