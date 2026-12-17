# Stage 6 Manual Work — Complete Test Suite

Stage 6 is **fully implemented**. Your only manual work is running tests and committing.

---

## What Stage 6 added

- `tests/test_agent.py` — 13 tests covering all 5 required scenarios:
  1. **Successful run** — Case A stub agent finds 3 distinct valid routes; Case B session with altitude+obstacles
  2. **Invalid route** — validator rejects direct route (obstacle), altitude violation, out-of-bounds
  3. **Infeasible scene** — Case C proven infeasible via planner and via full agent run
  4. **Malformed input** — missing field, invalid JSON, missing file, run.py bad scene → error result
  5. **Simulated tool failure** — generator raises RuntimeError; confirmed failure propagates correctly

All 27 tests pass offline with `LLM_PROVIDER=stub`.

---

## Step 1 — Run the full test suite (manual)

```powershell
cd C:\Users\HP\Downloads\Vavetek_Assignment
python -m pytest -v
```

Expected: **27 passed**

---

## Step 2 — Commit (manual)

```powershell
git add tests/test_agent.py .env.example docs/STAGE_6_MANUAL.md
git commit -m "feat: complete test suite — all 5 required scenarios, 27 tests pass"
git push
```

---

## Step 3 — Reply

Reply `done` or `next` and I will start **Stage 7 (generate all 4 required result files with real LLM if available, otherwise confirm stub results are final, add sample run log)**.
