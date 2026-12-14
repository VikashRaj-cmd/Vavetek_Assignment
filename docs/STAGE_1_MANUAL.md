# Stage 1 Manual Work (Architecture & Planning) — Step by Step

Do these steps in order. I will start **Stage 2 only after you reply** `done` or `next`.

---

## Step 0 — What Stage 1 created (already done by me)
Created/updated files:
- `docs/STAGE_1_PLAN.md` (architecture + algorithms + rules)
- `docs/STAGE_1_MANUAL.md` (this checklist)
- `README.md` (basic project readme)
- `.gitignore` (excludes secrets, venv, caches, local docs/zip)
- `results/.gitkeep`, `logs/.gitkeep` (empty folders tracked)
- Empty folders: `agent/`, `tools/`, `tests/`

Existing assignment files (DO NOT delete now): `datasets/`, `schema/`, `examples/`, PDF/DOCX.

---

## Step 1 — Review the plan (manual)
Open and read:
- `docs/STAGE_1_PLAN.md`

Confirm you understand these rules (interview-important):
- LLM selects tools/plans; **Python** does route generation, validation, metrics, ranking.
- Max **12 planning attempts** per request (1 attempt = 1 generator call + validation of returned candidates).
- Tool failure retry max **3** times.
- Route validity: every segment inside bounds, `z <= max_altitude`, distance to every obstacle box >= `clearance` (touching clearance ok, tol `1e-6`), total length <= `max_distance`.
- Distinct routes: some point on one route >= **1.5 m** away from every point on other, checked both directions; sample every **0.02 m**.
- Statuses: `ok` (3 routes), `partial` (1-2), `infeasible` (0, proven), `not_found` (0, budget exhausted), `error`.
- Session keeps previous constraints; only requested changes are applied.

---

## Step 2 — Verify Python (manual)
Run in PowerShell from project folder:
```powershell
cd C:\Users\HP\Downloads\Vavetek_Assignment\Vavetek_Assignment
python --version
```
Expected: `Python 3.10+` (3.11/3.12 also fine).

If not installed:
- Download from https://www.python.org/downloads/
- Install and check “Add Python to PATH”
- Reopen terminal and run `python --version` again.

---

## Step 3 — Confirm assignment inputs are present (manual)
Run:
```powershell
Get-ChildItem datasets
Get-ChildItem schema
Get-ChildItem examples
```
You should see:
- `case_a.json`, `case_b.json`, `case_c.json`
- `result.schema.json`
- `sample_result_case_a.json`

Do not hard-code these cases in code (we will read JSON dynamically).

---

## Step 4 — Pick a FREE LLM provider (manual, for later stages)
You need this for real agent runs. Tests will run offline with stubbed LLM.
The code must work with an **OpenAI-compatible** endpoint (config only).

### Option A (Recommended easiest local/free): Ollama
1. Install Ollama: https://ollama.com/download
2. Open terminal and pull a model:
   ```powershell
   ollama pull llama3.1
   ```
   (or another model you have)
3. Make sure Ollama is running (`ollama serve` usually runs automatically).
4. Later `.env` values:
   ```env
   LLM_PROVIDER=ollama
   LLM_BASE_URL=http://localhost:11434/v1
   LLM_MODEL=llama3.1
   LLM_API_KEY=ollama
   ```
No API key cost. Works offline.

### Option B (Free cloud, OpenAI-compatible): Groq
1. Create account: https://console.groq.com/
2. Create API key in Groq console.
3. Pick a supported model from Groq dashboard (free tier).
4. Later `.env` values:
   ```env
   LLM_PROVIDER=openai_compatible
   LLM_BASE_URL=https://api.groq.com/openai/v1
   LLM_MODEL=<model-from-groq-dashboard>
   LLM_API_KEY=<your-groq-key>
   ```

### Option C (Free cloud): OpenRouter free tier
1. Create account: https://openrouter.ai/
2. Create API key.
3. Choose a free model (marked free on OpenRouter).
4. Later `.env` values:
   ```env
   LLM_PROVIDER=openai_compatible
   LLM_BASE_URL=https://openrouter.ai/api/v1
   LLM_MODEL=<free-model-id>
   LLM_API_KEY=<your-openrouter-key>
   ```

### Option D (Free): Google AI Studio / Gemini (OpenAI-compatible endpoint)
1. Get key: https://aistudio.google.com/apikey
2. Use OpenAI-compatible endpoint (Google provides one).
3. Later `.env` values (example pattern):
   ```env
   LLM_PROVIDER=openai_compatible
   LLM_BASE_URL=https://generativelanguage.googleapis.com/v1beta/openai/
   LLM_MODEL=<gemini-model>
   LLM_API_KEY=<your-google-api-key>
   ```
(If endpoint/model naming differs, we’ll adjust config only, not code.)

### Other allowed free options (from assignment)
- Cerebras (OpenAI-compatible)
- Mistral (OpenAI-compatible)
- GitHub Models

**Important:** never commit real API keys. `.env` is already in `.gitignore`.

---

## Step 5 — Create local `.env` (optional now, manual)
You can do this now or in Stage 5. If you do now, create a file named `.env` in project root (DO NOT commit it).

Example (Ollama):
```env
LLM_PROVIDER=ollama
LLM_BASE_URL=http://localhost:11434/v1
LLM_MODEL=llama3.1
LLM_API_KEY=ollama
```

To create quickly in PowerShell (example Ollama):
```powershell
@"
LLM_PROVIDER=ollama
LLM_BASE_URL=http://localhost:11434/v1
LLM_MODEL=llama3.1
LLM_API_KEY=ollama
"@ | Set-Content -Path .env -Encoding UTF8
```
Change values for your chosen provider.

---

## Step 6 — Git initialize and connect to GitHub (manual)
You already gave the repo URL. Run these commands one by one.

### 6A. Check git
```powershell
git --version
```

### 6B. Initialize repo (if not already initialized)
```powershell
git init
```

### 6C. Set main branch
```powershell
git branch -M main
```

### 6D. Add remote
```powershell
git remote add origin https://github.com/VikashRaj-cmd/Vavetek_Assignment.git
```

If remote already exists, use:
```powershell
git remote set-url origin https://github.com/VikashRaj-cmd/Vavetek_Assignment.git
```

### 6E. Verify remote
```powershell
git remote -v
```

---

## Step 7 — Verify what will be committed (manual, IMPORTANT)
Run:
```powershell
git status
```

You should NOT see these files staged/added (they are ignored by `.gitignore`):
- `.env` (if you created it)
- `Vavetek_Assignment.zip` (if present)
- `venv/`, `__pycache__/`, `.pytest_cache/`

**Assignment files (KEEP in folder, as given):**
- `VAVETEK_Applicant_Assignment.pdf`
- `VAVETEK_Applicant_Assignment.docx`

These two PDF/DOCX files are kept in your folder and are **not** in `.gitignore` (per your instruction).  
Because of that, `git status` may show them as untracked — **that is OK**. Do **NOT** add them in Stage 1 commit commands. We will only add specific files using explicit `git add ...` commands.

---

## Step 8 — Stage 1 git commands (manual, run separately)
Run these exact commands one by one:

### Add files (Stage 1 only)
```powershell
git add .gitignore README.md docs/STAGE_1_PLAN.md docs/STAGE_1_MANUAL.md results/.gitkeep logs/.gitkeep
```

### Commit
```powershell
git commit -m "docs: add project plan, setup checklist, and repository ignore rules"
```

### Push
```powershell
git push -u origin main
```

If GitHub asks for login, sign in with your account (browser/PAT as configured on your system).

---

## Step 9 — If you want first commit to include only README (your example)
You gave this pattern:
```powershell
echo "# Vavetek_Assignment" >> README.md
git init
git add README.md
git commit -m "first commit"
git branch -M main
git remote add origin https://github.com/VikashRaj-cmd/Vavetek_Assignment.git
git push -u origin main
```
**Do NOT run this now** because `README.md` and git are being set up properly. Use Step 8 commands instead (cleaner).

If you already pushed a README-only first commit earlier, that's also okay; just run Step 8 (it will create a new commit on top).

---

## Step 10 — Reply to me
After you finish the manual steps, reply with:
- `done` or `next`

Then I will start **Stage 2: Geometry & Metrics Foundation** (deterministic 3D math + unit tests).

I will NOT start Stage 2 until you reply.