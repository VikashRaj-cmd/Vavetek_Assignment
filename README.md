# Autonomous 3D Navigation AI Agent

A Python AI agent that navigates a virtual drone from a start point to a destination in a simulated 3D environment. The agent interprets natural-language instructions, calls deterministic tools to generate and validate routes, retries when a route is invalid, and recommends the best valid route.

---

## Architecture

```mermaid
flowchart TD
    CLI["run.py (CLI)"]
    SM["session_manager.py\nload / merge / save constraints"]
    AG["llm_agent.py\nLLM tool-calling loop"]
    LLM["LLM Provider\n(OpenAI-compatible / Ollama / stub)"]

    subgraph Tools ["Deterministic Python Tools"]
        CI["check_infeasibility\n(planner.py)"]
        GR["generate_routes\n(route_generator.py)"]
        VR["validate_routes\n(route_validator.py + geometry.py)"]
        RK["rank_routes\n(route_ranker.py + metrics.py)"]
    end

    RB["result_builder.py\nbuild schema-compliant JSON"]
    LOG["logger.py\nJSONL event log"]
    OUT["result.json"]

    CLI --> SM
    SM --> AG
    AG <-->|tool selection| LLM
    AG -->|executes| CI
    AG -->|executes| GR
    GR -->|candidates| VR
    VR -->|valid routes| RK
    RK --> RB
    CI -->|infeasible?| RB
    RB --> OUT
    AG --> LOG
```

**Key design rule:** The LLM selects which tool to call and interprets natural language. All route generation, validation, metrics, and ranking are done by deterministic Python — never by the LLM.

---

## Project Structure

```
.
├── run.py                      # Single CLI entry point
├── agent/
│   ├── llm_agent.py            # LLM tool-calling loop (OpenAI-compatible / Ollama / stub)
│   ├── planner.py              # Deterministic planning loop + infeasibility detection
│   ├── prompts.py              # System prompt for the LLM
│   ├── result_builder.py       # Builds schema-compliant result JSON
│   ├── session_manager.py      # Loads/saves/merges session constraints
│   └── logger.py               # JSONL event logger
├── tools/
│   ├── geometry.py             # 3D geometry: distances, sampling, distinctness
│   ├── metrics.py              # Route length and min-clearance calculation
│   ├── route_generator.py      # Deterministic candidate route generation
│   ├── route_validator.py      # Full segment validation against all constraints
│   ├── route_ranker.py         # Sorts and selects distinct routes by preference
│   └── scene.py                # Scene JSON loading and validation
├── datasets/
│   ├── case_a.json             # One obstacle, altitude cap 9 m
│   ├── case_b.json             # Two obstacles, altitude cap 4 m
│   └── case_c.json             # Full wall — infeasible
├── results/
│   ├── result_A.json           # Case A output
│   ├── result_B.json           # Case B output (session)
│   ├── result_B_clearance.json # Case B clearance output (session)
│   └── result_C.json           # Case C output (infeasible)
├── tests/
│   ├── test_agent.py           # 5 required scenarios (all offline)
│   ├── test_generator.py
│   ├── test_geometry.py
│   ├── test_metrics.py
│   ├── test_session_manager.py
│   └── test_validator.py
├── schema/result.schema.json   # JSON Schema for result validation
├── logs/sample_run.jsonl       # Sample execution log
├── examples/
│   └── sample_result_case_a.json
├── requirements.txt
├── .env.example
└── .gitignore
```

---

## Setup

**Requirements:** Python 3.10+

```bash
# 1. Clone the repository
git clone https://github.com/VikashRaj-cmd/Vavetek_Assignment.git
cd Vavetek_Assignment

# 2. Install dependencies
pip install -r requirements.txt

# 3. Configure LLM provider
copy .env.example .env
# Edit .env — see Provider Configuration below
```

---

## Provider Configuration

Edit `.env` to select your LLM provider. The stub provider works fully offline with no API key.

**Offline (no API key needed):**
```env
LLM_PROVIDER=stub
```

**Groq / OpenRouter / Mistral / Google AI Studio (free tiers):**
```env
LLM_PROVIDER=openai_compatible
LLM_BASE_URL=https://api.groq.com/openai/v1
LLM_MODEL=llama-3.3-70b-versatile
LLM_API_KEY=your_key_here
```

**OpenRouter free tier:**
```env
LLM_PROVIDER=openai_compatible
LLM_BASE_URL=https://openrouter.ai/api/v1
LLM_MODEL=meta-llama/llama-3.3-70b-instruct:free
LLM_API_KEY=your_key_here
```

**Google AI Studio (Gemini):**
```env
LLM_PROVIDER=openai_compatible
LLM_BASE_URL=https://generativelanguage.googleapis.com/v1beta/openai
LLM_MODEL=gemini-2.0-flash
LLM_API_KEY=your_key_here
```

**Local Ollama:**
```env
LLM_PROVIDER=ollama
LLM_BASE_URL=http://localhost:11434/v1
LLM_MODEL=llama3.2
LLM_API_KEY=ollama
```

Switching providers requires only changing `.env` — no code changes.

---

## Run Commands

### Case A — Three routes, shortest preference
```bash
python run.py \
  --scene datasets/case_a.json \
  --request "Find three routes and recommend the shortest." \
  --out results/result_A.json \
  --session session.json
```

### Case B — Replan with new obstacles and altitude cap (same session)
```bash
python run.py \
  --scene datasets/case_a.json \
  --request "Use case B obstacles and limit altitude to 4 m." \
  --out results/result_B.json \
  --session session.json
```

### Case B clearance — Switch to greatest-clearance preference (same session)
```bash
python run.py \
  --scene datasets/case_a.json \
  --request "Now find the route with the greatest clearance among the feasible routes." \
  --out results/result_B_clearance.json \
  --session session.json
```

### Case C — Infeasible scene
```bash
python run.py \
  --scene datasets/case_c.json \
  --request "Find three routes and recommend the shortest." \
  --out results/result_C.json
```

Exit code is `0` whenever a result file is written (including `infeasible` and `error` statuses).

---

## Test Command

All 27 tests run offline with the stub LLM — no API key required:

```bash
python -m pytest -v
```

**Covered scenarios:**

| # | Scenario | Tests |
|---|----------|-------|
| 1 | Successful run | Case A (3 routes, status ok), Case B session |
| 2 | Invalid route | Obstacle clearance, altitude violation, out-of-bounds |
| 3 | Infeasible scene | Case C proven via planner and full agent run |
| 4 | Malformed input | Missing field, bad JSON, missing file, run.py bad scene |
| 5 | Simulated tool failure | Generator raises RuntimeError, confirmed propagation |

Expected output: **27 passed**

---

## Validate Result Files Against Schema

```bash
python -c "
import json
from jsonschema import validate
schema = json.load(open('schema/result.schema.json'))
for f in ['results/result_A.json','results/result_B.json',
          'results/result_B_clearance.json','results/result_C.json']:
    validate(instance=json.load(open(f)), schema=schema)
    print('PASS', f)
"
```

---

## How the Agent Works

1. `run.py` loads the scene JSON and session file (if provided).
2. `session_manager` merges the new request with existing constraints — only the fields explicitly mentioned in the request are updated; all others are retained.
3. `llm_agent` runs the tool-calling loop:
   - Calls `check_infeasibility` first — if proven infeasible, stops immediately.
   - Calls `generate_routes` with a strategy to get candidate waypoint lists.
   - Calls `validate_routes` — checks every path segment against bounds, altitude, obstacle clearance (≥ 0.5 m Euclidean), and max distance.
   - Repeats with different strategies until 3 distinct valid routes are found or 12 attempts are exhausted.
   - Calls `rank_routes` — sorts by preference (shortest or greatest clearance), applies the 1.5 m distinctness rule, assigns ranks.
4. `result_builder` produces a schema-compliant JSON result.
5. The session is saved for the next request.
6. Every tool call, validation outcome, retry, and decision is logged to `logs/` as one JSON object per line.

---

## Session Management

The `--session` flag enables stateful multi-request workflows:

```
Request 1: "Find three routes and recommend the shortest."
  → Loads Case A constraints from scene file

Request 2: "Use case B obstacles and limit altitude to 4 m."
  → Updates: obstacles=[O1,O2], max_altitude=4
  → Retains: start, goal, max_distance, clearance, preference

Request 3: "Now find the route with the greatest clearance."
  → Updates: preference=clearance
  → Retains: everything else from Request 2
```

---

## Output Statuses

| Status | Meaning |
|--------|---------|
| `ok` | 3 distinct valid routes found |
| `partial` | 1–2 routes found; search stopped or fewer proven to exist |
| `infeasible` | No valid route exists and this is mathematically justified |
| `not_found` | No valid route after 12 attempts, no proof of infeasibility |
| `error` | Malformed input or unrecovered LLM/tool failure |

---

## Assumptions

- The drone is a mathematical point — no physical dimensions or flight dynamics.
- Obstacle clearance is Euclidean distance from any point on any path segment to the nearest obstacle surface. Touching exactly the clearance boundary (within 1e-6 m tolerance) is valid.
- Route distinctness: two routes are distinct if some point on one is ≥ 1.5 m from every point on the other, checked in both directions, sampled every 0.02 m.
- "Case B" in a natural-language request resolves to `case_b.json` in the same folder as `--scene`.
- The stub LLM provider is deterministic and produces the same results as a real LLM for the public test cases.
- Scene files must follow the format in `datasets/` — the agent does not hard-code any scene values.

---

## Known Limitations

- The stub provider uses a fixed strategy sequence. A real LLM may choose different strategies and produce different (but equally valid) routes.
- Groq's free tier model availability changes frequently. If a model returns 404/400, switch to `LLM_PROVIDER=stub` or use OpenRouter/Google AI Studio.
- The infeasibility check covers wall-style blockages and invalid start/goal positions. More complex partial blockages may return `not_found` instead of `infeasible`.
- No GUI or 3D visualisation — results are JSON only.
- `--session` resolves case references relative to the `--scene` file's folder only.
