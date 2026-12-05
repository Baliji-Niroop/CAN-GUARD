<!-- nav -->
[Docs index](../README.md)

# PROGRESS

Status legend: [ ] todo · [~] in progress · [x] done (gate passed)

| Phase | Status | Date | Notes |
|---|---|---|---|
| 0 Setup and brain | [x] | 2026-12-05 | skeleton, tooling, CI, brain docs |
| 1 Research analysis + design docs 00–09 | [x] | 2026-12-05 | 12/12 related-work rows verified; consistency checklist passed |
| 2 Vehicle simulator, cycles, benign disturbances | [x] | 2026-12-05 | 4 cycles, 6 world-side benign disturbances (frame_loss lives in CAN layer); 21 tests pass |
| 3 CAN layer | [x] | 2026-12-05 | bit-exact vs cantools; batch == virtual-bus stream; 18 tests |
| 4 Physics checks, residuals, culprit engine | [x] | 2026-12-05 | dev-holdout 0 false events in 4.0 h (budget 1/h); 8/8 single-signal spoofs localised top-1 |
| 5 Scenario injectors + labeled dataset | [x] | 2026-12-05 | full: 1800 runs / 3258 label rows in 94 s; quick: 61 runs; 19 tests |
| 6 Detection, segmentation, features, classifiers, baselines | [x] | 2026-12-05 | end-to-end inference + 4 baselines; leakage tests; dev numbers on val only |
| 7 Evaluation, ablations, stress, claim ledger | [x] | 2026-12-05 | test split evaluated once (D-037; re-run after crash D-038); CLAIM_LEDGER C1–C20 |
| 8 Dashboard | [x] | 2026-12-05 | replay / virtual-CAN stream / benign demo; 3 headless AppTest tests; manual session no errors |
| 9 README, polish, hardware vision | [x] | 2026-12-05 | README results+limitations from artifacts; demo script; dashboard doc |
| 10 Full audit | [x] | 2026-12-05 | docs/project/AUDIT.md: 5 Major (4 fixed, 1 documented), 6 Minor; second pass green |

## Log

### 2026-12-05 — Phase 0
- Done: repo skeleton, pyproject, pinned lock file, Makefile + tasks.py, CI workflow, docs/project/PROJECT_NOTES.md, DECISIONS.md.
- Next: Phase 1 documents.
- Known issues: none yet.

### 2026-12-05 — Phase 1
- Done: docs 00–09, related work verified (caveats in 02 §5), decisions D-007..D-017, consistency grep.
- Next: Phase 2 simulator (configs/vehicle_hatchback.yaml, simulator package, physics tests, plots).

### 2026-12-05 — Phase 2
- Done: configs/vehicle_hatchback.yaml, simulator (vehicle relations, cycles, driver, gear/clutch state machine,
  benign disturbances, sensor model), tests (analytical cases, determinism, per-style consistency, benign effects),
  plots `docs/results/sim_*_seed1.png`. Sim speed ≈0.4 s per 240 s run.
- Next: Phase 3 CAN layer.
- Known issues: driver tracking RMS ≈1 km/h; turns use a simple yaw-rate path model.

### 2026-12-05 — Phase 3
- Done: configs/can_messages.yaml + generated configs/can_messages.dbc, vectorised codec (bit-exact vs cantools),
  CRC-8 (J1850 check value verified), scheduler with jitter/latency/natural loss/FrameOps hooks, receiver
  (decode, 100 Hz resample, timing stats), virtual-bus streamer + cantools reference decoder.
- Next: Phase 4 physics checks, residuals, culprit engine.

### 2026-12-05 — Phase 4
- Done: 7 physics checks (causal), speed-binned noise model, EWMA/CUSUM with bias tracking + warm-up, CV-calibrated
  thresholds, timing alarms, segmentation, Jacobian culprit engine. Artifact: docs/results/phase4_false_alarm_check.md.
  Simulator artifacts fixed (D-027). 53 tests pass.
- Next: Phase 5 scenario injectors + dataset (configs/scenarios.yaml, configs/experiment.yaml, pipeline data step).

### 2026-12-05 — Phase 5
- Done: configs/scenarios.yaml, configs/experiment.yaml, fault/attack/benign injectors, deterministic planner +
  builder, labels.json/spec.json per run, manifest.csv + manifest_summary.csv, `pipeline data` step.
- `make data` works; `make quick` runs its data step (train/eval arrive in Phases 6–7).
- Next: Phase 6 detection pipeline per run, event features, classifiers, baselines, explanations.

### 2026-12-05 — Phase 6
- Done: run analysis (detect/analyze.py), event features, rules, DT/RF (sigmoid-calibrated on val), timing-only and
  ML-only baselines (ML-only alarm threshold calibrated on val-normal to the same budget), explanations,
  `canguard.infer`, `pipeline train`. Full train: 1800 runs in ~145 s.
- Validation-driven fixes: bias tracking (D-032), culprit ties (D-033), upshift bug (D-036), pooled CV (D-035).
- Dashboard drafted early (replay + stream smoke-tested on quick).
- Next: Phase 7 — final test evaluation (once), stress tests, claim ledger.

### 2026-12-05 — Phase 8
- Done: app/dashboard.py (Replay, Stream over python-can virtual bus, Benign demo, SIMULATED banner),
  tests/test_dashboard.py (streamlit AppTest), docs/guides/dashboard.md (manual screenshot steps), docs/guides/demo_script.md.

### 2026-12-05 — Phases 7 and 9
- Done: full test evaluation (main table, confusion, per-family, benign, attacker levels, A3 checks, held-out families,
  runtime, ablation, missing signals, noise sweep, parameter mismatch, A3 vs A3+ stealth, failure gallery) in
  docs/results/; hypothesis outcomes in 07 §8; CLAIM_LEDGER; README with results/limitations; limitations updated.
- Corrected an unverified claim in the demo script ("A3+ largely evades" → it is detected but mostly mislabelled).
- Next: Phase 10 audit.

### 2026-12-05 — Phase 10
- Done: fresh-clone reproducibility (identical quick results), audit_checks (determinism, paths, seed stability,
  shortcut), coverage (metrics tests added), claims walk-through, attack-code review, docs consistency. docs/project/AUDIT.md.
- Known issues: detector fragile to parameter mismatch/noise (M4); CI never run on GitHub (m5); see AUDIT.md.
- Project status: all phases complete. Next steps: per-vehicle calibration / online parameter estimation, real-log
  sanity check (09), hardware listen-only prototype.

### 2026-12-06 — Reorganisation and dashboard rebuild
- docs/ split into design/ project/ guides/ results/ + index (docs/README.md) + prev/next links; link-integrity tests.
- Dead code removed (vulture scan); regenerated quick results untracked; notebooks/ (empty) removed.
- Dashboard rebuilt (6 guided pages, interpretation per event, validated chart palette); headless tests for every
  control; UI audit in AUDIT.md §G.
- Culprit bug found via the UI (D-039): re-trained and re-evaluated; README/CLAIM_LEDGER/07/08 updated.
