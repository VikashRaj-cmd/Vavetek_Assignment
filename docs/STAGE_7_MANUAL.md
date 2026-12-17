# Stage 7 Manual Work — Result Files and Sample Log

Stage 7 is **fully implemented**. Your only manual work is committing.

---

## What Stage 7 added

- All 4 required result files regenerated fresh and schema-validated:
  - `results/result_A.json` → `ok`, 3 routes, preference=shortest
  - `results/result_B.json` → `ok`, 3 routes, altitude=4, obstacles=[O1,O2]
  - `results/result_B_clearance.json` → `ok`, 3 routes, preference=clearance
  - `results/result_C.json` → `infeasible`, code=WALL_SEPARATES_START_GOAL
- `logs/sample_run.jsonl` — real execution log covering all 4 runs, showing:
  - `agent_start`, `constraints_applied`
  - `tool_call` for `check_infeasibility`, `generate_routes`, `validate_routes`, `rank_routes`
  - `validation` events with `valid` and `rejected` routes and `failed_checks`
  - `decision` events with attempt count and distinct_valid count
  - `session_saved`, `result_written`
- `.gitignore` updated to allow `logs/sample_run.jsonl` while excluding all other runtime logs

---

## Step 1 — Commit (manual)

```powershell
git add .gitignore logs/sample_run.jsonl docs/STAGE_7_MANUAL.md
git add results/result_A.json results/result_B.json results/result_B_clearance.json results/result_C.json
git commit -m "feat: final result files and sample run log"
git push
```

---

## Step 2 — Reply

Reply `done` or `next` and I will start **Stage 8 (README.md — setup, run, test commands, architecture diagram, assumptions, known limitations)**.
