<!-- nav -->
[Docs index](../README.md) · [← 06_detection_classification_design](06_detection_classification_design.md) · [08_limitations_and_ethics →](08_limitations_and_ethics.md)

# 07 — Evaluation plan (pre-registered 2026-12-05, before any experiment)

All data is simulated. Thresholds and hyper-parameters are tuned **only on validation data**. The test split is
evaluated **once** for the final numbers (logged in DECISIONS.md when it happens).

## 1. Hypotheses
- **H1.** CAN-Guard (physics + ML) achieves higher attack-vs-fault macro-F1 than `ml_only` on the test split.
- **H2.** On held-out families (attacks `ramp`, `replay`; fault `drift`), CAN-Guard's detection recall exceeds
  `ml_only`'s.
- **H3.** A3 (`coordinated`) detection recall is at least 20 percentage points lower than A2 single-signal recall.
- **H4.** `timing_only` detects A1 attacks, `flooding` and `suspension` with recall ≥ 0.9 but A2 value spoofs with
  recall < 0.5.
- **H5.** Fewer than 10 % of benign look-alike scenarios produce an event classified `attack`.
- **H6.** Culprit top-1 accuracy on detected single-signal scenarios (A2 + faults) is ≥ 0.7; top-3 ≥ 0.9.

Hypotheses can fail; failures are reported as such.

## 2. False-alarm budget
≤ **1 false event per hour** of simulated normal driving, calibrated on validation normal runs.

## 3. Splits
- By **run**, never by window. Disjoint seed ranges: train seeds 10 000–19 999, validation 20 000–29 999,
  test 30 000–39 999. Tests assert disjoint run IDs.
- Default proportions of runs: 60 / 20 / 20.
- **Held-out family split:** a separate model trained without `ramp`, `replay`, `drift` scenarios; evaluated on test
  scenarios of those families.

## 4. Matching events to ground truth
An event matches a labeled scenario if [t_on, t_off] overlaps [start, end + 2 s]. The event's true class is the
class of the matched scenario (`benign` → `benign_disturbance`); unmatched events are `normal` (false alarms).
A scenario is **detected** if at least one event matches it with t_on ≤ end + 2 s.

## 5. Metrics
- Detection per family: recall, precision, F1; false events per hour on normal runs and on benign runs.
- **Time to detect** = t_on − start for detected scenarios: median and 95th percentile.
- **Culprit:** top-1, top-3, and set accuracy (true target ∈ suspect set) for scenarios with targets.
  For multi-signal (A3) scenarios, top-1 is correct if it is any target.
- **Classification:** confusion matrix over {normal, fault, attack, benign_disturbance} on matched events;
  macro-F1; per-family breakdown; attack-vs-fault macro-F1 on events whose truth ∈ {fault, attack}.
- Benign handling: fraction of benign scenarios with any event classified `attack`.
- Runtime: decoded frames/s through the full detector on one core; per-event classification latency.
  (Supports "light enough to consider for embedded ports", not a claim of embedded feasibility.)

## 6. Experiments
1. Main table: four systems (`timing_only`, `ml_only`, `physics_only`, `canguard`).
2. Ablation: remove each physics check in turn (re-calibrated on validation).
3. Missing signals: drop each signal (and each message) at inference; checks depending on it are masked.
4. Noise sweep: sensor noise × {0.5, 1, 1.5, 2, 3} in test data, detector calibrated at ×1.
5. Parameter mismatch: simulator tyre radius ±3 %, ±6 % and final drive ±2 % while detector keeps nominal values.
6. Attacker levels: A1 vs A2 vs A3 recall and classification, with written analysis of which checks A3 satisfies.
7. Failure gallery: worst 10 mistakes (missed attacks, attacks called faults, benign called attack) with plots.
8. Shortcut check (audit): regenerate test attacks with shifted parameter distributions; performance should be stable.

## 7. Reporting
`make eval` writes markdown + CSV tables and PNG figures into `docs/results/` and `results_summary.md` (generated
numbers only, with seed and config hash). README/docs quote only numbers that appear there; `CLAIM_LEDGER.md`
maps each claim to its artifact.

## 8. Outcomes (added after the single test evaluation, D-037/D-038; sections 1–7 unchanged)
Source: `docs/results/` (test split, SIMULATED). See `docs/project/CLAIM_LEDGER.md`.

| Hypothesis | Outcome |
|---|---|
| H1 physics+ML beats ML-only on attack-vs-fault macro-F1 | **Supported**: 0.738 vs 0.664 |
| H2 higher held-out-family recall than ML-only | **Partly**: ramp 0.67 vs 0.53, replay 0.82 vs 0.76, drift 0.80 vs 0.80 (tie) |
| H3 A3 recall ≥ 20 points below A2 single-signal | **Rejected**: A3 1.00 vs A2 single-signal 0.84 — our A3 ignores pedals/slip and is caught by `pedal_accel`. The stronger A3+ is still detected (1.00) but only 29 % classified attack |
| H4 timing-only: A1/flooding/suspension ≥ 0.9, A2 < 0.5 | **Supported**: 1.00 / 1.00 / 1.00, A2 0.23 |
| H5 < 10 % of benign scenarios classified attack | **Supported**: 0.3 % (run level 1.1 %) |
| H6 culprit top-1 ≥ 0.7, top-3 ≥ 0.9 | **Supported**: 0.747 / 0.935 |

Other results not anticipated by the pre-registration: false alarms rise sharply under parameter mismatch
(16–117 /h) and doubled sensor noise (23 /h); ramp attacks are almost never classified as attacks; the ML-only
baseline exceeded the false-alarm budget on test (2.04 /h) although calibrated to it on validation.
