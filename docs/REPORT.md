# CAN-Guard: telling sensor faults from cyberattacks on a CAN bus

[Project README](../README.md) · [Learning guide](GUIDE.md) · Report · [Interview Q&A](INTERVIEW_QA.md) · [Raw results](results/results_summary.md)

> All data in this report is **simulated**. No real vehicle was used. Every number comes from `docs/results/`,
> produced by `python tasks.py all`.

## 1. Problem
Modern cars connect their computers (ECUs) with the CAN bus. CAN has no sender authentication, so a compromised
unit can send a false value such as "speed = 0". Separately, sensors fail. Both show up as a signal that does not
make sense, but the right response differs: an attack needs a security response, a fault needs a workshop visit.

**Question:** when a signal looks wrong, is it being spoofed or is the sensor broken, and which signal is it?

## 2. Idea
A moving car obeys physics, so its signals must agree with each other. Examples: left and right wheel speeds differ
only by turning; engine RPM equals wheel speed times the gear ratio; speed changes match the measured acceleration.
We compute how much each rule is broken (a *residual*), watch for lasting violations, then study *how* the
violation behaves: faults look messy (noisy, drifting, frozen), spoofed values look clean and abrupt, or carry bad
counters and checksums.

This is not a new idea. Physics-based CAN intrusion detection exists in the literature. This project builds a
small, reproducible version and measures it honestly.

## 3. System
| Stage | What it does | Code |
|---|---|---|
| Simulator | Vehicle model driven by a speed profile (city stop-and-go, highway); adds sensor noise and benign effects | `simulator/` |
| CAN layer | Packs 5 messages into frames (DBC file), adds a 4-bit rolling counter and CRC-8, timing jitter, virtual bus | `can_layer/` |
| Injection | Adds a fault or an attack to a drive and records ground-truth labels | `scenarios/` |
| Physics checks | 7 residuals: front L/R wheels, rear L/R wheels, wheel axles, engine vs wheels, speed vs acceleration, steering vs yaw, pedals vs acceleration | `physics/checks.py` |
| Detector | Residual / noise level = z-score; EWMA smoothing; CUSUM accumulates lasting deviation; threshold set so normal drives give at most 1 false alarm per hour; consecutive alarms merge into one *event* | `detect/` |
| Culprit | A signature matrix says which checks each signal would break; the best match names the suspect signal | `physics/signature_matrix.py` |
| Classifier | Features of each event (duration, onset sharpness, noise ratio, flatness, bad CRC count, which checks fired...) go to a decision tree or random forest | `classify/` |
| Output | verdict (`fault`, `attack`, `benign_disturbance`), suspect signal, confidence, plain-language reason | `infer.py` |

## 4. Experiment
- **Attacks (4):** fixed value, constant offset, step, replay. Attacker A1 injects extra frames with wrong counters
  or CRC. Attacker A2 knows the protocol and replaces values in the real frames, so only physics can catch it.
- **Faults (4):** stuck-at, dropout, noise increase, drift.
- **Benign look-alikes (7):** tyre-size change, payload change, ABS braking, clutch slip, speed bump, lost frames,
  wheel spin. They disturb the physics but must not be called attacks.
- **Data (full profile):** 700 drives of 2 to 5 minutes: 100 normal, 600 with a scenario (15 scenario types,
  equal share). Split 60 / 20 / 20 into train, validation, test, with separate random-seed ranges.
- **Rules followed:** thresholds and model settings were chosen on validation data only. The test split is used
  only to report results.
- **Systems compared:** timing-only IDS (looks at counters and CRC only), physics + hand-written rules, physics +
  decision tree, physics + random forest. The last three share one detector.

## 5. Results (test split)
| System | Recall | Event precision | False alarms / h | Median time to detect | Attack-vs-fault macro-F1 | 4-class macro-F1 |
|---|---|---|---|---|---|---|
| Timing-only IDS | 0.31 | 1.00 | 0.00 | 0.07 s | 0.46 | 0.20 |
| Physics + rules | 0.89 | 0.95 | 0.00 | 0.16 s | 0.53 | 0.18 |
| Physics + decision tree | 0.89 | 0.95 | 0.00 | 0.16 s | 0.76 | 0.72 |
| Physics + random forest | 0.89 | 0.95 | 0.00 | 0.16 s | 0.92 | 0.90 |

Source: `docs/results/main_results.csv`. Recall = share of injected scenarios that raised at least one event. False
alarms were measured on 20 normal test drives (1.19 h).

**Detection by type (random forest, `per_family_canguard_rf.csv`):**
- All four attack types are detected 100 % of the time (8 to 10 scenarios each).
- Faults are detected less often: stuck-at 60 %, noise increase 80 %, dropout 88 %, drift 89 %.
- Stuck-at, noise and drift are slow to detect (median 5 to 7 s) because they start small.

**Culprit signal:** the correct signal is ranked first in 77 % of detected single-signal scenarios. Dropout is the
weakest (43 %).

**Confusion matrix** (`confusion_canguard_rf.csv`, events): 70 of 79 fault events and 39 of 43 attack events are
labelled correctly. 188 of 199 benign events are labelled benign; 7 benign events are dismissed as normal and 4 are
called faults; none is called an attack.

![confusion](results/confusion_canguard_rf.png)

Further figures: [time to detect](results/time_to_detect.png) (histogram by scenario class) and
[attack precision-recall and ROC](results/pr_roc_attack.png) (attack vs rest, detected events).

## 6. What the results mean
- **Physics is what finds the problems.** The timing-only IDS finds only 31 %, because attacker A2 sends correct
  counters and CRC. Physics-based detection finds 89 %.
- **The classifier is what tells attack from fault.** The detector is identical for the last three systems.
  Hand-written rules reach 0.53 on attack-vs-fault, the tree 0.76, the forest 0.92.
- **Zero false alarms on normal drives** in 1.19 h, within the budget of 1 per hour.

## 7. Limits (be honest about these)
1. **Simulated data.** The detector uses the same family of physics as the simulator, so real cars will be harder.
2. **Small test set.** About 34 attack and 37 fault scenarios, 1.19 h of normal driving. No confidence intervals
   were computed. Treat differences of a few percent as noise. Zero false alarms in 1.19 h does not prove the
   rate is below 1 per hour with confidence.
3. **Limited coverage.** 4 attacks, 4 faults, 2 driving cycles, one vehicle model. Flooding, message suspension,
   multi-signal coordinated attacks and other fault types were removed from this version and were not tested.
4. **A smart attacker can win.** An attacker who forges every related signal consistently can defeat physics
   checks. Only attackers A1 and A2 were tested here.
5. **Model mismatch.** The detector knows the vehicle parameters. A real car needs per-vehicle calibration.
   Robustness to wrong parameters or higher noise was not measured in this version.
6. **Counter and CRC are illustrative**, not AUTOSAR SecOC.

## 8. Future work
Real CAN logs through a listen-only adapter; per-vehicle calibration; more attack types; confidence intervals via
repeated seeds; porting the residuals and a small tree to embedded C.

## 9. Reproduce
```powershell
.venv\Scripts\python tasks.py all     # data, train, evaluate (about 2 min)
.venv\Scripts\python tasks.py test    # 87 tests
```
Results are written to `docs/results/` (tables: [results_summary.md](results/results_summary.md)). Everything is
seeded and deterministic.

---
Next: practise with [INTERVIEW_QA.md](INTERVIEW_QA.md), or go back to the [README](../README.md).
