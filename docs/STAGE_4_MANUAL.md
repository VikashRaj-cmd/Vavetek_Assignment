# Stage 4 Manual Work (Session, Logging, Planner, Result Builder) — Step by Step

Do these steps in order. I will start **Stage 5 only after you reply** `done` or `next`.

---

## What Stage 4 added (already done by me)
- `agent/session_manager.py` — loads/saves session, resolves `case B` from scene folder, extracts request constraint updates, merges only requested changes (keeps other constraints).
- `agent/logger.py` — JSONL logger (one JSON object per line).
- `agent/planner.py` — deterministic planning loop (max 12 attempts; 1 attempt = 1 generator call + validation of returned candidates), distinct-route selection, proven-infeasibility checks (wall blocks cross-section, start/goal invalid, distance limit).
- `agent/result_builder.py` — builds schema-shaped result (`ok/partial/infeasible/not_found/error`, `shortfall`, `error`, explanation, metrics).
- `tests/test_session_manager.py` — verifies Case A -> Case B obstacles+altitude keeps other constraints; preference-only update keeps others.

Local test result (I ran): `14 passed` (`python -m pytest -q`).

---

## Important git note (READ THIS)
`VAVETEK_Applicant_Assignment.pdf` and `VAVETEK_Applicant_Assignment.docx` are **already tracked by git** (from an earlier `git add .` commit). 
- You asked to keep these files in the folder — keep them.
- But because they are tracked, they are already in GitHub history.
- **Do NOT use `git add .`** anymore. Use explicit file adds only.
- If you later want them removed from GitHub but kept locally, tell me and I’ll give safe commands (`git rm --cached ...`) — but I will not do it unless you ask.

---

## Step 1 — Review code (manual, interview important)
Open and understand:
- `agent/session_manager.py`
- `agent/planner.py`
- `agent/result_builder.py`
- `agent/logger.py`

Be ready to explain:
- How session preserves unchanged constraints.
- How "Use case B obstacles..." is resolved from the same folder as `--scene`.
- How attempt counting works (max 12).
- How proven infeasibility is detected (and why we do not guess).
- How `partial` vs `not_found` is chosen.

---

## Step 2 — Run tests yourself (manual)
```powershell
cd C:\Users\HP\Downloads\Vavetek_Assignment\Vavetek_Assignment
python -m pytest -q
```
Expected: all tests pass (currently 14 passed).

---

## Step 3 — Check git status (manual)
```powershell
git status
```
Confirm only Stage 4 files are untracked/changed. Do **NOT** add PDF/DOCX.

---

## Step 4 — Add only Stage 4 files (manual)
```powershell
git add agent/logger.py agent/planner.py agent/result_builder.py agent/session_manager.py tests/test_session_manager.py docs/STAGE_4_MANUAL.md
```

---

## Step 5 — Commit (manual)
```powershell
git commit -m "feat: add session management, planning loop, and result builder"
```

---

## Step 6 — Push (manual)
```powershell
git push
```

---

## Step 7 — Reply
Reply with:
- `done` or `next`

Then I’ll start **Stage 5 (LLM agent + tool-calling integration, provider config, stubbed LLM for offline tests, run.py CLI skeleton)**. I will not start Stage 5 before your reply.