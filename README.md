# Vavetek_Assignment

Autonomous 3D Navigation AI Agent (Vavetek AI SDE take-home assignment).

## Current status
- **Stage 1 complete**: Architecture and technical planning.
- See `docs/STAGE_1_PLAN.md` for the full design.
- See `docs/STAGE_1_MANUAL.md` for step-by-step manual setup/checklist.

## Planned run interface (will be implemented in later stages)
```bash
python run.py --scene datasets/case_a.json --request "Find three routes and recommend the shortest." --out results/result_A.json --session session.json
```

## Notes
- Uses deterministic Python for route generation/validation/metrics.
- LLM is used for agent planning/tool selection (configurable provider, OpenAI-compatible endpoint).
- No API keys or secrets are committed.
