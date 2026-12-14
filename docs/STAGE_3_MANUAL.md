# Stage 3 Manual Work (Scene + Validator + Generator + Ranker) — Step by Step

Do these steps in order. I will start **Stage 4 only after you reply** `done` or `next`.

---

## What Stage 3 added (already done by me)
- `tools/scene.py` — loads/validates scene JSON and builds normalized constraints.
- `tools/route_validator.py` — validates full route (start/goal, 2..30 waypoints, bounds, altitude, obstacle clearance over full path segments/samples, max distance). Returns checks + failed checks + metrics.
- `tools/route_generator.py` — deterministic candidate route generator (direct, y+/y- detours, over-top, margin variants, corridor/gap scan) with bounds/altitude clamping.
- `tools/route_ranker.py` — ranking (0.001m tie rule) + distinct-route selection (1.5m separation, both directions).
- `tests/test_validator.py` — invalid direct route rejected, sample Case A routes valid, Case B altitude violation rejected, malformed route rejected.
- `tests/test_generator.py` — generator finds valid distinct routes for Case A and respects Case B altitude.

Local test result (I ran): `6 passed` (`tests/test_validator.py tests/test_generator.py`).

Quick sanity (I ran): Case A generator produced 3 distinct valid routes (example: corridor_y_2.50 / corridor_y_7.50 / detour_z_over).

---

## Step 1 — Review code (manual, interview important)
Open and understand:
- `tools/scene.py`
- `tools/route_validator.py`
- `tools/route_generator.py`
- `tools/route_ranker.py`

Be ready to explain:
- Why validation checks the **whole segment/path** (sampling + segment-to-box distance), not only waypoints.
- How invalid routes are rejected (`failed_checks`).
- How candidate strategies differ (side detour, over detour, corridor/gap scan).
- How distinctness and ranking are enforced after validation.

---

## Step 2 — Run Stage 3 tests yourself (manual)
```powershell
cd C:\Users\HP\Downloads\Vavetek_Assignment\Vavetek_Assignment
python -m pytest -q tests/test_validator.py tests/test_generator.py
```
Expected: `6 passed`.

Optional (run all tests so far):
```powershell
python -m pytest -q
```

---

## Step 3 — Check git status (manual)
```powershell
git status
```
Important:
- `VAVETEK_Applicant_Assignment.pdf` / `.docx` may appear untracked — KEEP them in folder, but **do NOT add/commit**.
- You may see `__pycache__/` or `.pytest_cache/` only if not ignored; they are ignored by `.gitignore`.

---

## Step 4 — Add only Stage 3 files (manual)
```powershell
git add tools/scene.py tools/route_validator.py tools/route_generator.py tools/route_ranker.py tests/test_validator.py tests/test_generator.py docs/STAGE_3_MANUAL.md
```

---

## Step 5 — Commit (manual)
```powershell
git commit -m "feat: add route validation, candidate generation, and ranking logic"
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

Then I’ll start **Stage 4 (agent orchestration core: session manager, logging, result builder/schema-shaped output, attempt limits/retry handling)**. I will not start Stage 4 before your reply.