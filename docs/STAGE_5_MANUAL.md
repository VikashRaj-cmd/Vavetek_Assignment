# Stage 5 Manual Work — LLM Agent Integration

Stage 5 is **fully implemented by the AI**. Your manual work is only git commits and one free API key setup.

---

## What Stage 5 added (already done)

- `agent/llm_agent.py` — LLM tool-calling loop (OpenAI-compatible + Ollama + offline stub). The LLM selects tools; deterministic Python executes them.
- `agent/prompts.py` — System prompt for the agent.
- `run.py` — Single CLI entry point (`--scene`, `--request`, `--out`, `--session`). Exit code 0 always when result file is written.
- `.env.example` — Provider config template (no secrets).
- `requirements.txt` — `openai`, `python-dotenv`, `jsonschema`, `pytest`.

All 4 required result files verified:
- `results/result_A.json` → status `ok`, 3 routes
- `results/result_B.json` → status `ok`, 3 routes, altitude=4, obstacles=[O1,O2]
- `results/result_B_clearance.json` → status `ok`, preference=clearance
- `results/result_C.json` → status `infeasible`, code=WALL_SEPARATES_START_GOAL

All pass JSON schema validation. All 14 tests still pass.

---

## Step 1 — Install dependencies (manual, one-time)

```powershell
cd C:\Users\HP\Downloads\Vavetek_Assignment
pip install -r requirements.txt
```

---

## Step 2 — Set up your free LLM API key (manual)

You need a free API key for real (non-stub) runs. Recommended: **Groq** (fastest free tier, supports tool calling).

1. Go to https://console.groq.com → sign up free → create API key
2. Copy `.env.example` to `.env`:
   ```powershell
   copy .env.example .env
   ```
3. Edit `.env` and fill in:
   ```
   LLM_PROVIDER=openai_compatible
   LLM_BASE_URL=https://api.groq.com/openai/v1
   LLM_MODEL=llama-3.3-70b-versatile
   LLM_API_KEY=your_groq_key_here
   ```

**For offline/stub testing only** (no API key needed):
```
LLM_PROVIDER=stub
```

---

## Step 3 — Test the CLI (manual, verify it works)

With stub (offline):
```powershell
# Make sure .env has LLM_PROVIDER=stub
python run.py --scene datasets/case_a.json --request "Find three routes and recommend the shortest." --out results/result_A.json --session session.json
python run.py --scene datasets/case_a.json --request "Use case B obstacles and limit altitude to 4 m." --out results/result_B.json --session session.json
python run.py --scene datasets/case_a.json --request "Now find the route with the greatest clearance among the feasible routes." --out results/result_B_clearance.json --session session.json
python run.py --scene datasets/case_c.json --request "Find three routes and recommend the shortest." --out results/result_C.json
```

Expected outputs:
- `result_A.json` → `"status": "ok"`, 3 routes
- `result_B.json` → `"status": "ok"`, `max_altitude: 4.0`, obstacles `["O1","O2"]`
- `result_B_clearance.json` → `"status": "ok"`, `"preference": "clearance"`
- `result_C.json` → `"status": "infeasible"`

---

## Step 4 — Run tests (manual)

```powershell
python -m pytest -q
```
Expected: **14 passed**

---

## Step 5 — Commit Stage 5 (manual)

```powershell
git add agent/llm_agent.py agent/prompts.py run.py .env.example requirements.txt docs/STAGE_5_MANUAL.md
git add results/result_A.json results/result_B.json results/result_B_clearance.json results/result_C.json
git commit -m "feat: LLM agent integration, run.py CLI, provider config, all 4 result files"
git push
```

**Do NOT add `.env`** — it contains your API key.

---

## Step 6 — Reply

Reply `done` or `next` and I will start **Stage 6 (session management tests, full test suite for all 5 required scenarios, offline stub tests)**.
