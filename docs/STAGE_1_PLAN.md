# Stage 1 - Project Architecture and Technical Planning

## Goal
Lock the architecture, algorithms, interfaces, and verification plan before writing implementation code. This stage ensures the final project satisfies every assignment rule.

## What was verified (existing inputs)
- `datasets/case_a.json`, `case_b.json`, `case_c.json` present and match assignment.
- `schema/result.schema.json` present (schema v1.0, strict status rules).
- `examples/sample_result_case_a.json` present (reference format).
- No source code exists yet; this will be built from scratch.

## Final Project Structure (planned)
```text
Vavetek_Assignment/
  run.py                      # CLI entrypoint (one-command interface)
  requirements.txt
  .env.example
  .gitignore
  README.md
  agent/
    __init__.py
    llm_agent.py              # LLM tool-calling loop (agent-driven)
    prompts.py                # System/user prompt templates
    session_manager.py        # Load/save/merge session constraints
  tools/
    __init__.py
    geometry.py               # 3D math: distances, sampling, segment-box checks
    route_generator.py        # Deterministic candidate route generation
    route_validator.py        # Validates full segments against all constraints
    metrics.py                # length_m, min_clearance_m
    route_ranker.py           # ranking + distinct-route selection
    scene.py                  # scene loading/normalization helpers
  tests/
    test_geometry.py
    test_validator.py
    test_ranking.py
    test_agent_flow.py        # stubbed LLM: success/invalid/malformed/tool-failure
    test_infeasible.py
  results/                    # required output files
  logs/                       # JSONL run logs
  docs/
    STAGE_1_PLAN.md
  datasets/                   # provided (do not hard-code)
  schema/                     # provided
  examples/                   # provided
```

## CLI Contract (must match assignment)
```bash
python run.py --scene datasets/case_a.json --request "Find three routes and recommend the shortest." --out results/result_A.json [--session session.json]
```
Rules:
- Exit code `0` whenever a result file is written (including `infeasible`/`error`).
- `--session` loads prior constraints and applies only requested changes.
- "Case B" in request resolves to `case_b.json` in the same folder as `--scene`.
- No manual steps.

## Core Design Decisions

### 1) LLM = planner/tool selector, Python = truth
- LLM interprets natural language into intent (preference/constraint changes) and chooses tools.
- Deterministic Python computes routes, lengths, clearances, validation, ranking.
- LLM never decides validity or computes metrics.

### 2) Provider config (no code changes)
`.env` / env vars:
- `LLM_PROVIDER` = `openai_compatible` | `ollama`
- `LLM_BASE_URL` (e.g. OpenAI-compatible endpoint or `http://localhost:11434/v1`)
- `LLM_MODEL`
- `LLM_API_KEY` (empty allowed for local Ollama)
- `LLM_TIMEOUT_S` (optional)

Implementation uses the official `openai` Python client pointed at `base_url` (works for OpenAI-compatible providers and Ollama's OpenAI-compatible endpoint). Provider switch is config-only.

### 3) Agent tool-calling loop
Exposed tools (LLM-callable):
- `load_scene(scene_path)` / use already-loaded scene context
- `update_constraints(current, request, scene_dir)` -> structured constraint patch (deterministic parser assisted by LLM for intent; final constraints validated in code)
- `generate_routes(constraints, strategy, attempt, count)` -> candidate routes
- `validate_routes(candidates, constraints)` -> pass/fail + failed checks + metrics for valid ones
- `rank_routes(valid_routes, preference)` -> ranked top distinct routes

Agent loop:
1. Build state (scene + session + request).
2. Ask LLM to plan next action (tool call).
3. Execute tool in Python, append JSONL log event.
4. Feed tool result back to LLM.
5. Repeat until agent has final answer or budgets exhausted.
6. Python enforces hard limits (max 12 planning attempts, max 3 tool-call retries per failing tool call).

Safety net: if LLM is unavailable/misbehaves, a deterministic fallback planner runs the same tools (so tests/offline mode still produce valid results). This keeps agent-driven design while guaranteeing robustness.

### 4) Route generation strategies (deterministic)
Generator returns candidates (waypoints) using geometric strategies around obstacle AABBs:
- `direct` (start->goal) baseline.
- `detour_y_plus` / `detour_y_minus` (go around obstacle on Y side).
- `detour_z_over` (climb over obstacle top, respecting altitude cap).
- `corner_detours` (route via obstacle corner offsets with clearance margin).
- `adaptive_offset` (increase lateral/vertical offset based on previous failures).

Each attempt may emit multiple candidates; all are validated. Strategies chosen by LLM; code also cycles strategies to avoid repeats.

### 5) Validation (the critical correctness layer)
For each route:
- Waypoint/shape checks: first=start, last=goal, 2..30 points, numeric finite.
- Segment checks (all segments): sample points every `0.02 m` (and include endpoints) and verify:
  - inside bounds (inclusive, tol `1e-6`)
  - `z <= max_altitude + 1e-6`
  - Euclidean distance to every obstacle AABB >= `clearance - 1e-6`
- Also compute min segment-to-box distance analytically for metric accuracy (sampling used for robust coverage; analytic min used for reported clearance / final check).
- Total length <= `max_distance + 1e-6`.

Obstacle distance: point-to-AABB distance in 3D; segment-to-AABB via closest-point-on-segment to box (clamp + param t in [0,1]). Touching clearance exactly is valid.

### 6) Metrics
- `length_m`: sum of Euclidean segment lengths, rounded/reported to 3 decimals.
- `min_clearance_m`: minimum distance from any route point/segment to any obstacle box; +inf if no obstacles (but handle gracefully), reported to 3 decimals.
- Tolerance acceptance ±0.01 m handled by calculation precision.

### 7) Distinctness rule (exact)
Two routes distinct if some sampled point of one is >= `1.5 m` away from every sampled point of the other, checked in BOTH directions. Sampling step `0.02 m` along polyline.
Selection algorithm: keep routes in rank order, accept next only if distinct from all already accepted. Aim >1.5m by using clearly different strategies/offsets.

### 8) Ranking (exact)
`shortest`: length asc; tie if abs diff <= 0.001 then min_clearance desc; then fewer waypoints; then lexicographic waypoint order.
`clearance`: min_clearance desc; tie <=0.001 then length asc; then fewer waypoints; then lexicographic waypoint order.

### 9) Status/shortfall logic
- `ok`: 3 distinct valid routes.
- `partial`: 1-2 distinct valid routes. `shortfall.kind` = `proven` (can justify no more distinct routes exist, e.g. space exhausted) or `budget_exhausted`.
- `infeasible`: 0 routes AND proven (e.g. start/goal invalid, or inflated obstacle blocks full cross-section / no corridor within bounds+altitude+clearance). kind `proven`.
- `not_found`: 0 routes after 12 attempts, no proof. kind `budget_exhausted`.
- `error`: malformed input or unrecovered tool/LLM failure after bounded retries. Includes `error.code/message`.

Honesty: only validator-passed routes go in `routes`. Never mark infeasible without justification.

### 10) Session management
`session.json` stores:
```json
{
  "scene_id": "A",
  "scene_path": "datasets/case_a.json",
  "constraints": { "start":..., "goal":..., "max_altitude":..., "max_distance":..., "clearance":..., "obstacles":[...], "bounds":..., "preference":"..." },
  "history": [{"request":"...","result_status":"..."}]
}
```
On new request with existing session:
- keep all prior constraints
- apply only requested changes (preference change, altitude limit, obstacle set / "Use case B ...", etc.)
- resolve "case B" -> `case_b.json` in folder of `--scene`
- save updated session

### 11) Logging (JSONL)
`logs/run_<timestamp>.jsonl` (and keep a sample). Events:
- `run_start`, `request_parsed`, `tool_call`, `tool_result`, `validation`, `retry`, `decision`, `run_end`
Each line: JSON object with timestamp, event, details.

### 12) Testing (offline, one command)
`pytest -v`
Covers:
- successful run (stubbed LLM) -> valid result JSON
- invalid route -> validator rejects
- infeasible scene (case C) -> status infeasible with proven reason
- malformed input -> error status/MALFORMED_INPUT
- simulated tool failure -> bounded retry then handled

Stubbed LLM: fake client returns predetermined tool calls/responses; no network.

## Required Runs / Outputs (Stage 7 target)
- `results/result_A.json` (Case A, shortest, 3 routes)
- `results/result_B.json` (same session, Case B obstacles + altitude 4m, keep others)
- `results/result_B_clearance.json` (same session, greatest clearance)
- `results/result_C.json` (infeasible, justified)

## Manual Work You Must Do (Stage 1)
1. **Review this plan**: open `docs/STAGE_1_PLAN.md` and confirm the approach makes sense.
2. **Decide LLM provider for real runs** (free): pick one (Groq / Google AI Studio / OpenRouter free / Ollama local). You will put keys in local `.env` only (never commit).
3. **Confirm Python installed** (3.10+): run the check command below.
4. **No secrets**: do not create `.env` with real keys yet unless you want; we will create `.env.example` in Stage 5.
5. **Reply** with `done` or `next` when Stage 1 is reviewed so I start Stage 2.

## Commands You Can Run Now (manual verification)
```powershell
# 1) Confirm workspace files
Get-ChildItem -Force
Get-ChildItem datasets
Get-ChildItem schema
Get-ChildItem examples

# 2) Confirm Python version (need 3.10+)
python --version

# 3) Read the stage plan
Get-Content docs\STAGE_1_PLAN.md
```

## Stage 1 Exit Criteria
- [x] Existing assignment files inspected.
- [x] Architecture and module boundaries defined.
- [x] Validation/distinctness/ranking/status rules mapped to implementation.
- [x] LLM tool-calling + deterministic validation strategy defined.
- [x] Session/logging/testing strategy defined.
- [x] Manual steps documented.
- [ ] You review and reply `done`/`next`.

## Next Stage (after your confirmation)
**Stage 2 - Geometry & Metrics Foundation**: implement `tools/geometry.py` and `tools/metrics.py` with deterministic math (distance, point/segment-to-box, sampling, length, clearance), plus unit tests.
