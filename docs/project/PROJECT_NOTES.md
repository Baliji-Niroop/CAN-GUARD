<!-- nav -->
[Docs index](../README.md)

# CAN-Guard — project notes

**Goal:** watch in-vehicle CAN signals (SIMULATED), check them against vehicle physics, and label each
suspicious event as `normal`, `fault` (sensor failure), or `attack` (spoofing/injection), naming the
suspect signal(s). Defensive research only, on a simulator.

## Rules that never bend
- Honesty over impressiveness. Every number in docs comes from an artifact the code produced
  (`docs/results/`). Unverified things are marked `UNVERIFIED`. Never invent citations or results.
- Docs before code, tests with code, audit after code.
- One phase at a time; gate = acceptance criteria pass + `docs/project/PROGRESS.md` updated.
- Don't ask the human unless truly blocked; choose a default and log it in `docs/project/DECISIONS.md`.
- Simulation is simulation — never claim real-car results.
- Prefer simple, explainable methods; complexity must earn its place through an ablation.
- Physics-based CAN IDS is NOT novel; never imply CAN-Guard invented it.

## Repo map
- `configs/` YAML: vehicle, CAN messages, scenarios, experiment (seeds, splits, thresholds).
- `src/canguard/simulator` vehicle model, driving cycles, benign disturbances.
- `src/canguard/can_layer` DBC generation, encode/decode, counters/CRC, virtual bus, jitter.
- `src/canguard/physics` checks, residuals, signature matrix (culprit localization).
- `src/canguard/scenarios` fault / attack / benign injectors + labeler.
- `src/canguard/detect` normalization, EWMA/CUSUM, event segmentation.
- `src/canguard/classify` event features, rules, models, baselines.
- `src/canguard/eval` splits, metrics, ablations, stress tests, report generation.
- `src/canguard/pipeline.py` CLI entry: `python -m canguard.pipeline --profile quick|full data|train|eval|all`.
- `app/dashboard.py` Streamlit dashboard. `docs/` design docs, progress, decisions, claim ledger, audit.

## Commands (Makefile targets; `python tasks.py <target>` works without make)
`setup` `lint` `test` `quick` `data` `train` `eval` `dashboard` `all` `audit`.
Local venv: `.venv\Scripts\python` (Windows). Deps pinned in `requirements-lock.txt`.

## Status (2026-12-05)
All phases 0–10 complete. Results: docs/results/ (test split evaluated once, D-037/D-038); claims: docs/project/CLAIM_LEDGER.md;
audit: docs/project/AUDIT.md. Do not re-tune on test. Pool size capped at 8 workers (16 GB RAM).

## Resume Protocol
At the start of every session read `docs/project/PROJECT_NOTES.md`, `docs/project/PROGRESS.md`, `docs/project/DECISIONS.md`, then continue
from the first unchecked item in PROGRESS.md. At the end of every work session update PROGRESS.md and commit.
