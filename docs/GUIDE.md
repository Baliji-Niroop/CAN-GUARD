# CAN-Guard learning guide

[Project README](../README.md) · Learning guide · [Report](REPORT.md) · [Interview Q&A](INTERVIEW_QA.md) · [Raw results](results/results_summary.md)

Read this to understand the whole project, stage by stage, with pointers to the code. After it, read
[REPORT.md](REPORT.md) (the results) and practise with [INTERVIEW_QA.md](INTERVIEW_QA.md).

All data is **simulated**. Numbers quoted here come from `docs/results/` (test split) or from `configs/`.

---

## 1. The project in one minute

Cars connect their computers (ECUs) with a **CAN bus**. CAN has no sender authentication, so a hacked unit can
broadcast a fake value ("speed = 0") and everyone believes it. Separately, sensors break.

Both show up as a signal that makes no sense, but the response differs: attack means security response, fault means
repair. **CAN-Guard checks whether the signals still obey physics, and when they do not, decides if the cause is an
attack or a fault, and which signal is the culprit.**

Because no real car is available, a **simulator** produces drives, injects attacks and faults, and records the
ground truth, so the detector can be measured honestly.

## 2. Concepts you must know

| Term | Meaning |
|---|---|
| ECU | A small computer in the car (engine, brakes, steering, dashboard). |
| CAN bus | Shared two-wire network ECUs use to broadcast messages. No authentication. |
| Frame / message | One CAN packet: an ID and up to 8 data bytes. One message carries several signals. |
| Signal | One physical quantity packed into bits of a message (for example wheel speed, 12 bits). |
| DBC file | Text file describing how signals are packed into messages (`configs/can_messages.dbc`). |
| Rolling counter | A 4-bit number that goes 0..15 and wraps; a receiver expects each frame to be the next. |
| CRC | A checksum over the frame; a wrong CRC means the frame was altered or forged. |
| Spoofing / injection | An attacker sends fake frames or overwrites values. |
| Replay | An attacker plays back a recording of real, valid frames from earlier. |
| Sensor fault | A hardware problem: frozen, noisy, drifting or dropping out. |
| Residual | Measured value minus what physics predicts from the other signals. Near 0 means consistent. |
| z-score | Residual divided by its normal noise size. Above about 3 is unusual. |
| EWMA | Exponentially weighted moving average: smooths a signal, recent samples count more. |
| CUSUM | Cumulative sum: adds up small deviations above an allowance, so lasting problems stand out. |
| Threshold | The CUSUM level at which a check raises an alarm. |
| False alarm | An event on a normal drive. The budget here is 1 per hour. |
| Event | One continuous stretch of alarm (nearby alarms are merged). |
| Benign look-alike | Normal driving that disturbs physics (ABS braking, tyre change). It must not be called an attack. |
| Ground truth | What the simulator really injected. Only available because the data is simulated. |
| Train / validation / test | Data to fit models / to tune thresholds and settings / to report final numbers once. |
| Macro-F1 | F1 averaged over classes equally, so rare classes are not hidden. |
| Calibration (probability) | Adjusting a classifier so a score of 0.8 really means about 80 % correct. |

## 3. Pipeline overview

```
simulate drive  ->  inject fault / attack  ->  pack into CAN frames  ->  decode, resample to 100 Hz
   (sim.py)          (scenarios/)               (can_layer/)               (receiver.py)
                                                                               |
        verdict + suspect + reason  <-  classifier  <-  event features  <-  7 physics checks -> z -> CUSUM -> events
          (infer.py, explain.py)      (classify/)       (features.py)        (physics/checks.py, detect/)
```

`python -m canguard.pipeline --profile full all` runs three steps:

| Step | What happens | Code |
|---|---|---|
| `data` | Plan 700 drives, simulate, inject, write labels | `scenarios/labeler.py` |
| `train` | Fit the noise model and thresholds on validation normal drives, analyse every drive, fit classifiers | `eval/runner.py` |
| `eval` | Score the held-out test split, write tables and figures to `docs/results/` | `eval/report.py` |

## 4. Stage by stage

### 4.1 Simulator (`src/canguard/simulator/`)
- Time step 100 Hz. `cycles.py` builds a target-speed profile (`city_stop_go` or `highway`) plus turns, roundabouts
  and lane changes.
- `sim.py` `simulate()` runs a driver (PI speed controller, gear shifts with clutch) and a vehicle:
  engine torque curve, gear ratios, aerodynamic and rolling resistance, brake force, tyre slip, and a yaw model
  from the steering angle (understeer gradient, 0.15 s lag). Wheel speeds come from rigid-body kinematics.
- `sensor_model()` turns truth into measurements: per-run bias, white noise, 10 Hz IMU low-pass, and a wheel-speed
  sensor that reads exactly 0 below 0.5 km/h.
- The 12 signals: 4 wheel speeds, engine RPM, gear, clutch, throttle, brake pressure, steering angle, longitudinal
  acceleration, yaw rate.
- The vehicle is a **generic** 5-speed hatchback (1000 kg, 2.45 m wheelbase). Every value in
  `configs/vehicle_hatchback.yaml` is an assumption, not a real car.
- `vehicle.py` holds the closed-form relations that the physics checks reuse.

### 4.2 CAN layer (`src/canguard/can_layer/`)
Five messages (`configs/can_messages.yaml`):

| Message | ID | Period | Signals |
|---|---|---|---|
| WheelSpeeds | 0x0A0 | 10 ms | 4 wheel speeds |
| EngineData | 0x0C0 | 10 ms | engine RPM, gear, clutch |
| Steering | 0x120 | 10 ms | steering angle |
| Pedals | 0x110 | 20 ms | throttle, brake pressure |
| Dynamics | 0x130 | 20 ms | acceleration, yaw rate |

- `codec.py`: vectorised bit packing (Intel byte order, factor and offset). Tested bit-exact against `cantools`.
- Every message has a **4-bit counter** (bits 48 to 51) and an **8-bit CRC** (bits 56 to 63): CRC-8 J1850, poly
  0x1D, init 0xFF, xor-out 0xFF, over the 2 ID bytes and data bytes 0 to 6. It is **illustrative**, not AUTOSAR
  SecOC, and offers no cryptographic protection.
- `frames.py` `schedule_frames()`: one frame per period with a random phase, timing jitter, 0.25 to 0.6 ms bus
  latency and rare random loss (probability 0.00002 per frame). Attacks and some benign effects are **FrameOps**:
  functions that edit the frame plan before encoding.
- `receiver.py`: decode frames, resample to a 100 Hz grid with last-value hold, and compute **timing statistics**
  per 100 ms bin: frame-rate ratio, counter errors (a step other than +1 to +3 mod 16), CRC errors, near-duplicates
  and the longest gap in periods.
- `bus.py`: a `python-can` *virtual* bus used by tests to prove the streaming path equals the batch decoder.

### 4.3 Scenarios and labels (`src/canguard/scenarios/`)
Four **attacks** (`attacks.py`), each at level A1 or A2:
- **fixed value**: pin a signal to a constant (30 % of the time exactly 0).
- **constant offset**: add a moderate offset (0.3 to 2 times the signal's typical size).
- **step**: add a large offset (2 to 6 times).
- **replay**: play back the same message from at least 20 s earlier.
- **A1 (naive)** injects *extra* frames next to the real ones, with random or stale counters and, 70 % of the time,
  a bad CRC. **A2 (protocol-aware)** overwrites values *inside the real frames* with valid counters and CRC.
- Attacks last 2 to 60 s.

Four **faults** (`faults.py`, 5 to 60 s): **stuck-at** (frozen), **dropout** (reads 0 in short segments, 30 % also
lose frames), **noise increase** (noise 5 to 30 times larger, ramped in), **drift** (slow growing offset). Faults do
not touch counters or CRC (except dropout with lost frames).

Seven **benign look-alikes** (`benign.py`): tyre-size change, payload change, ABS braking, clutch slip, speed bump,
lost frames, wheel spin on a slippery road.

`labeler.py`:
- `plan_dataset()` makes the run list: 15 scenario types in equal shares, plus normal drives. 15 % of scenario
  drives get a second, later scenario.
- Splits are 60 / 20 / 20, dealt per class so each scenario type appears in every split. Seeds come from separate
  ranges (train 10000+, val 20000+, test 31000+).
- `build_run()` simulates, injects and schedules frames. It is **deterministic**: the same spec gives identical
  frames, so the full dataset is rebuilt on demand instead of stored.
- Every drive keeps a `labels.json` with the exact start, end, targets and parameters of each scenario.

Dataset sizes: **full** = 700 drives (100 normal, 600 with a scenario, 2 to 5 min); **quick** = 61 drives.

### 4.4 Seven physics checks (`physics/checks.py`)
All use only past samples (causal) and are masked when they do not apply (for example no engine check while the
clutch is pressed). If an input signal is missing the check is masked.

| Check | Residual in plain words |
|---|---|
| `wheel_front_lr` | Front right minus front left speed, minus what the yaw rate predicts |
| `wheel_rear_lr` | Rear right minus rear left speed, minus yaw rate times rear track |
| `wheel_axle` | Measured front-axle speed minus the speed predicted from the rear wheels, yaw and tyre slip |
| `engine_wheel` | Engine RPM minus the RPM predicted from front wheel speed and gear, relative |
| `speed_accel` | IMU acceleration minus the derivative of reference wheel speed |
| `steer_yaw` | Yaw rate minus the steady-state yaw predicted from steering angle and speed |
| `pedal_accel` | IMU acceleration minus the acceleration predicted from throttle, brake, gear and RPM |

### 4.5 Noise model and detector (`physics/residuals.py`, `detect/detector.py`)
1. **Noise model.** From validation *normal* drives: per check and per speed band (under 20, 20 to 60, over
   60 km/h) take the median (centre) and 1.4826 times the median absolute deviation (sigma), with a floor.
2. **z-score** = (residual minus tracked bias minus centre) / sigma. The bias tracker learns each drive's sensor
   offsets quickly in the first 20 s (no detection then), afterwards slowly (time constant 120 s) and only while
   |z| < 2, so a real fault is not learned away.
3. **EWMA** with lambda 0.1 smooths z.
4. **Two-sided CUSUM**: `S = max(0, S + e - k)` with allowance k = 1.0 (one for each sign; the larger is used),
   capped at 1.2 times the threshold so an alarm ends soon after the cause ends.
5. **Alarm** when S passes the check's threshold.
6. **Timing alarms** per message: a CRC or counter error in the bin, frame rate above 1.5 times nominal for 200 ms,
   or a gap longer than 5 periods. These are painted on the *next* bin, so detection stays causal.
7. **Events**: alarms from all checks and messages within 1 s of each other merge into one event; events shorter than
   0.1 s are dropped. An event records which checks and messages fired.
8. **Calibration** (`calibrate_thresholds`, `calibrate_with_cv`): thresholds are the smallest values that keep
   normal validation drives within the false-alarm budget (1 event per hour overall). A safety margin is chosen by
   2-fold cross-validation inside the validation set (3.0 on the full profile).

### 4.6 Culprit localisation (`physics/signature_matrix.py`)
A constant error on signal *i* moves the 7 residuals in a characteristic pattern. At the event's operating point the
code estimates, by finite differences of the check equations, how much each check moves per unit change of each
signal, divided by the noise. That is the Jacobian J (signals by checks). The culprit is the signal whose column of J
best matches the observed pattern (cosine similarity of the median z, with an RMS term for noisy faults). Ties
within 5 % are all kept in a **suspect set** and broken by the signed fit and by which signal changed behaviour most.

### 4.7 Features and classifiers (`classify/`)
- `features.py` builds **49 features** per event: shape (duration, peak z, onset sharpness, noise ratio, return to
  normal), which checks fired and how strongly, driving context (speed, brake, throttle), protocol evidence (counter
  errors, CRC errors, rate ratio, gaps, which messages), culprit confidence, and behaviour of the suspect signal
  (flatness, exact-zero share, at-sensor-limit share, **replay similarity** from normalised cross-correlation, timing
  jitter).
- `model.py`: `EventClassifier` wraps a **decision tree** (depth 6) or a **random forest** (300 trees), both with
  balanced class weights, then sigmoid-calibrated on validation events. Classes: `normal`, `fault`, `attack`,
  `benign_disturbance`. The pinned feature list stops a stray column from becoming a model input.
- `rules.py`: hand-written rules (bad CRC means attack, frozen means fault, and so on), used as the "physics + rules"
  baseline.
- `baselines.py`: the timing-only baseline (protocol anomaly means attack, else fault).
- `explain.py`: turns the verdict, suspect and evidence into a plain-language sentence.
- `infer.py`: `verdicts()` runs the whole chain for one drive and returns verdict, confidence, suspect, reason.

### 4.8 Evaluation (`eval/`)
- `matching.py`: an event matches a scenario if it overlaps the scenario window extended by a 2 s grace; unmatched
  events count as `normal` truth (false alarms).
- `metrics.py` definitions:
  - **recall**: share of scenarios with at least one matched event.
  - **false alarms per hour**: unmatched events on normal drives divided by their hours.
  - **event precision**: share of events that match a real scenario.
  - **time to detect**: first matched event start minus scenario start.
  - **macro-F1 (4-class)**: over all events. **Attack-vs-fault macro-F1**: over events whose truth is fault or attack.
  - **culprit top-1**: the first-ranked suspect is a true target (single-signal scenarios that were detected).
- Four systems are compared. Physics + rules, + decision tree and + random forest share one set of events; the
  timing-only system uses events built from timing alarms alone.
- `report.py` writes `docs/results/`: three CSVs, a confusion matrix, an ROC/PR figure, a time-to-detect histogram and
  `results_summary.md`.

### 4.9 Dashboard (`app/`)
`streamlit run app/dashboard.py` (or `python tasks.py dashboard`). Two pages:
- **Investigate a drive**: choose a simulated drive, see what the simulator did next to what CAN-Guard concluded,
  the timeline, the evidence, the suspect ranking and a plain-language explanation.
- **Results**: the comparison of the four systems, per-type results and the limits.

## 5. Results cheat sheet (test split)

| Item | Value |
|---|---|
| Recall, physics-based systems | 0.89 (attacks 1.00, faults 0.78); timing-only 0.31 |
| False alarms in 1.19 h of normal driving | 0 |
| Attack-vs-fault macro-F1 | rules 0.53, tree 0.76, forest 0.92 |
| 4-class macro-F1, forest | 0.90 |
| Median time to detect | 0.16 s |
| Culprit top-1 (single signal) | 0.77 |
| Weakest | stuck-at faults 60 % detected; dropout culprit 43 % |
| Benign events called attack | 0 of 199 |
| Tests | 85 |

## 6. Code map

| Folder | Role |
|---|---|
| `configs/` | Vehicle, CAN messages, scenario ranges, experiment settings |
| `src/canguard/simulator/` | Vehicle, driver, cycles, sensors |
| `src/canguard/can_layer/` | DBC, codec, counter and CRC, frame scheduler, receiver, virtual bus |
| `src/canguard/scenarios/` | Attacks, faults, benign effects, dataset planning and labels |
| `src/canguard/physics/` | Seven checks, noise model, culprit ranking |
| `src/canguard/detect/` | CUSUM, timing alarms, events, calibration, `analyze()` that chains it all |
| `src/canguard/classify/` | Features, rules, models, explanations |
| `src/canguard/eval/` | Matching, metrics, training orchestration, report |
| `src/canguard/pipeline.py`, `infer.py` | Command-line entry and per-drive inference |
| `app/` | Streamlit dashboard |
| `tests/` | 87 tests: codec, physics, simulator, injectors, metrics, classifier, dashboard |

## 7. Try it and show it

```powershell
.venv\Scripts\python tasks.py all         # about 2 min
.venv\Scripts\python tasks.py dashboard
```
A good 5-minute walkthrough:
1. Open **Investigate a drive**, choose "Attack injected", and show ground truth next to CAN-Guard's verdict.
2. Pick a fault and show why it is called a fault (noisy or frozen, protocol clean).
3. Pick a benign drive (for example ABS braking) and show it is not called an attack.
4. Open **Results** and explain physics vs timing-only, then the limits.

## 8. Settings worth knowing (`configs/experiment.yaml`)
| Setting | Meaning |
|---|---|
| `false_alarm_budget_per_h` | Allowed false alarms per normal hour (1.0) |
| `event_match_grace_s` | How far after a scenario an event still counts as a hit (2.0 s) |
| `detector.ewma_lambda`, `cusum_k` | Smoothing and CUSUM allowance (0.1, 1.0) |
| `detector.warmup_s` | Learning period without detection (20 s) |
| `detector.merge_gap_s` | Alarms closer than this merge into one event (1 s) |
| `profiles.quick/full` | Number and length of drives |

## 9. Tests map
`test_can_layer` (codec, CRC, DBC, round trip, jitter), `test_simulator` (closed-form physics, benign effects),
`test_physics` (residuals on normal data, culprit localisation), `test_scenarios` (determinism, protocol tell-tales,
labels), `test_classify` (end-to-end inference, no-leakage, features), `test_metrics`, `test_dashboard`.

---
Next: [REPORT.md](REPORT.md) for the results, then [INTERVIEW_QA.md](INTERVIEW_QA.md). Back to the [README](../README.md).
