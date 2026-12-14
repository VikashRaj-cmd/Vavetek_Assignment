# Stage 2 Manual Work (Geometry & Metrics Foundation) — Step by Step

Do these steps in order. I will start **Stage 3 only after you reply** `done` or `next`.

---

## What Stage 2 added (already done by me)
- `tools/__init__.py`
- `tools/geometry.py` (3D math: distance, point-to-box, segment-to-box, polyline sampling/length, bounds check, distinctness check, clearance)
- `tools/metrics.py` (route length + min clearance metrics)
- `tests/__init__.py`
- `tests/test_geometry.py`
- `tests/test_metrics.py`

Local test result (I ran): `6 passed`.

---

## Step 1 — Review the code (manual, important for interview)
Open and understand these files:
- `tools/geometry.py`
- `tools/metrics.py`
- `tests/test_geometry.py`

You should be able to explain:
- How 3D Euclidean distance is calculated.
- How point-to-AABB (axis-aligned box) distance works.
- How segment-to-box minimum distance is found (endpoints + axis crossings + interval minima).
- Why we sample segments every `0.02 m` for validation/distinctness checks.
- How distinctness is checked in both directions (>= 1.5 m rule).
- Why LLM does not do these calculations.

---

## Step 2 — Install dependencies locally (manual)
From project folder:
```powershell
cd C:\Users\HP\Downloads\Vavetek_Assignment\Vavetek_Assignment
python -m pip install --upgrade pip
python -m pip install pytest
```

(We will add `requirements.txt` in a later stage; this is just to run Stage 2 tests now.)

---

## Step 3 — Run Stage 2 tests yourself (manual)
```powershell
python -m pytest -q tests/test_geometry.py tests/test_metrics.py
```
Expected: all tests pass.

Optional extra sanity check:
```powershell
python -c "from tools.geometry import segment_to_box_distance; print(segment_to_box_distance([1,5,2],[9,5,2],[4,3,0],[6,7,5])); print(segment_to_box_distance([3.4,7.6,2],[6.6,7.6,2],[4,3,0],[6,7,5]))"
```
Expected approx: `0.0` and `0.6`.

---

## Step 4 — Confirm git status (manual)
```powershell
git status
```
You may see `VAVETEK_Applicant_Assignment.pdf` / `.docx` as untracked (that is OK because you asked to keep them in folder). **Do not add them**.

---

## Step 5 — Stage 2 commit commands (run separately)
Add only Stage 2 files:
```powershell
git add tools/__init__.py tools/geometry.py tools/metrics.py tests/__init__.py tests/test_geometry.py tests/test_metrics.py docs/STAGE_2_MANUAL.md
```

Commit:
```powershell
git commit -m "feat: add 3d geometry utilities and route metric calculations"
```

Push:
```powershell
git push
```

---

## Step 6 — Reply to me
After you run tests and (optionally) push, reply:
- `done` or `next`

Then I’ll start **Stage 3 (Route Validator + deterministic route generator strategies)**. No Stage 3 work will start before your reply.