<!-- nav -->
[Docs index](../README.md)

# Claim ledger

Every performance or novelty claim made in README.md or docs/, mapped to the artifact that supports it.
All numbers: **SIMULATED DATA**, test split, full profile, produced by `python -m canguard.pipeline --profile full eval`
(script `src/canguard/eval/report.py`) from the frozen pipeline after the culprit fix (D-037/D-038/D-039). Seeds: test split
31000+ (`configs/experiment.yaml`); data plan is deterministic (`src/canguard/scenarios/labeler.py:plan_dataset`).

| # | Claim (where) | Value | Artifact |
|---|---|---|---|
| C1 | Detection recall over fault+attack scenarios, CAN-Guard (README) | 0.853 (attack 0.908, fault 0.797) | `docs/results/main_results.csv` row canguard_rf |
| C2 | False alarms on normal driving within the 1 event/h budget (README) | 0.29 /h (1 event in 3.44 h) | `main_results.csv` fa_per_h_normal, fa_events_normal |
| C3 | Event precision (README) | 0.980 | `main_results.csv` event_precision |
| C4 | Attack-vs-fault macro-F1: CAN-Guard RF vs ML-only vs physics-only rules (README, H1) | 0.771 vs 0.664 vs 0.610 | `main_results.csv` attack_vs_fault_macro_f1 |
| C5 | 4-class macro-F1 CAN-Guard RF / DT (README) | 0.751 / 0.609 | `main_results.csv` macro_f1_4class |
| C6 | Benign look-alike scenarios with an attack-classified event (README, H5) | 0.3 % scenario level, 1.1 % run level | `main_results.csv` benign_attack_rate; `benign_lookalikes.csv` ALL row |
| C7 | Culprit top-1 / top-3 / set accuracy, single-target detected scenarios (README, H6) | 0.766 / 0.942 / 0.922 | `main_results.csv` culprit_* |
| C8 | Median / 95th-percentile time to detect (README) | 0.21 s / 11.7 s | `main_results.csv` ttd_median_s, ttd_p95_s |
| C9 | Timing-only IDS: A1 recall 1.00, A2 recall 0.23; flooding & suspension 1.00 (README, H4) | as stated | `attacker_levels.csv`, `recall_by_family_systems.csv` |
| C10 | ML-only baseline FA rate on test above budget despite validation calibration | 2.04 /h | `main_results.csv` row ml_only |
| C11 | A3 detected in 14/14 test scenarios, mainly via `pedal_accel` (H3 rejected) | recall 1.00; pedal_accel in 96 % of A3 events | `attacker_levels.csv`, `a3_checks.csv` |
| C12 | A3+ (slip-aware, pedals spoofed) still raises events but only 43 % classified attack; detection later (median 1.7 s) | recall 1.00, classified_attack 0.429 | `stealth_analysis.csv` |
| C13 | Ramp attacks are mostly classified as faults | class acc 0.13 | `per_family_canguard_rf.csv` attack/ramp |
| C14 | Held-out families: detection recall CAN-Guard vs ML-only — ramp 0.67 vs 0.53, replay 0.82 vs 0.76, drift 0.80 vs 0.80 (H2 partly supported) | as stated | `held_out_families.csv` |
| C15 | Removing the WheelSpeeds message drops recall to 0.20; removing Dynamics to 0.45 | as stated | `missing_signals.csv` |
| C16 | Sensor noise ×2 / ×3 (detector calibrated at ×1) raises FA to 22.7 /h / 292 /h | as stated | `noise_sweep.csv` |
| C17 | Parameter mismatch (tyre radius ±3–6 %, final drive ±2 %) raises FA to 15.7–117 /h | as stated | `parameter_mismatch.csv` |
| C18 | Removing `pedal_accel` lowers recall 0.853 → 0.782; removing timing checks → 0.761 | as stated | `ablation_checks.csv` |
| C19 | Runtime: ~1.1 M frames/s analysis, ~22 ms per classification call (single process, desktop CPU, Python) | indicative only | `runtime.csv` |
| C20 | Phase-4 gate: 0–1 false events in 4.0 h dev-holdout normal driving (physics checks only) | 0.25 /h | `docs/results/phase4_false_alarm_check.md` (`scripts/phase4_fa_check.py`, seeds 20000+/50000+) |
| N1 | Novelty: CAN-Guard does **not** claim physics-based detection or localization as new (README, docs 00/02) | — | `docs/design/02_research_analysis.md` §4 (verified prior art) |
| N2 | Contribution = open reproducible pipeline + attack-vs-fault + benign look-alikes + tiered attacker + stealth analysis | qualitative | code + docs; no external benchmark claimed |
