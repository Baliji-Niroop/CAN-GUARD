# CAN-Guard

**Watches in-vehicle CAN signals, checks them against vehicle physics, and decides whether a suspicious signal is
normal, a sensor fault, or a cyberattack — and names the suspect signal.**

> ⚠️ **SIMULATED DATA ONLY.** Every signal, frame, fault, attack and result in this repository comes from our own
> vehicle simulator. Nothing has been run on, or validated against, a real car. Defensive research only.

## The problem (plain language)
Inside a car, the engine, brake, steering and dashboard computers talk over a shared network called the CAN bus.
It was designed decades ago with no authentication: any device on the bus, such as a compromised infotainment unit
or a cheap OBD dongle, can send a fake message such as "speed is 0", and the other computers believe it.

Separately, sensors fail. A wheel-speed sensor can freeze, a connector can loosen, a wire can pick up noise.

Both problems look identical on the bus: a number that does not make sense. Most detectors only say "anomaly".
But the correct response differs completely: a **cyberattack** needs a security response, a **sensor fault** needs a
workshop visit. CAN-Guard answers: *when a signal looks wrong, is it being lied about or is it broken, and which
signal is it?*

It works because a moving car obeys physics: wheel speeds, engine RPM, gear, steering, yaw rate and acceleration must
agree with each other. CAN-Guard checks that agreement and then studies how the disagreement behaves over time, since
broken sensors fail in messy, physical ways while spoofed values tend to be clean, abrupt, repeated or
timing-inconsistent.

## What is (and is not) new
Physics/plausibility-based CAN intrusion detection **already exists** — e.g. SAID (USENIX Security 2022), Intel's
patent US 11354406 and Lesi et al. (ESCAR USA 2021) on physics-based detection and localization. CAN-Guard does
**not** claim to invent it. Its contribution is an engineering and evaluation one:
1. an open, reproducible pipeline: simulator → CAN layer (DBC, counters, CRC, jitter, virtual bus) → labelled
   scenario generator → detector → classifier → evaluation;
2. explicit **attack-vs-fault discrimination**, with benign look-alikes (tyre change, ABS, clutch slip…) that must
   not raise attack alarms;
3. **culprit localization** with a context-dependent signal-by-check signature (Jacobian);
4. a **tiered attacker model** (A1 naive, A2 protocol-aware, A3 physics-aware) with an honest stealth analysis;
5. missing-signal, noise and parameter-mismatch stress tests and a physics-vs-ML ablation;
6. Indian driving flavour: stop-and-go city cycles and a generic Indian 5-speed manual hatchback parameter set.

Verified related work: [`docs/design/02_research_analysis.md`](docs/design/02_research_analysis.md). All documentation: [`docs/README.md`](docs/README.md).

## Architecture
```mermaid
flowchart LR
  SIM[Vehicle simulator<br/>cycles, driver, benign effects, sensor noise] --> INJ[Fault / attack injectors]
  INJ --> CAN[CAN layer<br/>DBC, counters, CRC, jitter]
  CAN -->|parquet or python-can virtual bus| DEC[Decoder + 100 Hz grid + timing stats]
  DEC --> PHY[7 physics checks -> z-scores]
  DEC --> TIM[Timing / counter / CRC checks]
  PHY --> DET[EWMA + CUSUM, events]
  TIM --> DET
  DET --> CUL[Culprit engine<br/>signature Jacobian]
  DET --> FEAT[Event features]
  CUL --> FEAT
  FEAT --> CLS[Decision tree / random forest]
  CLS --> OUT[verdict + suspect + confidence + explanation]
```
Details: [`docs/design/03_architecture.md`](docs/design/03_architecture.md), physics in
[`docs/design/04_vehicle_model_spec.md`](docs/design/04_vehicle_model_spec.md), threat model in
[`docs/design/05_threat_and_fault_model.md`](docs/design/05_threat_and_fault_model.md), detector in
[`docs/design/06_detection_classification_design.md`](docs/design/06_detection_classification_design.md).

## Quickstart (3 commands)
```bash
python -m venv .venv && . .venv/bin/activate   # Windows: .venv\Scripts\activate
python tasks.py setup quick                    # or: make setup quick   (~3 min: data, train, eval on a tiny profile)
python tasks.py dashboard                      # or: make dashboard     -> http://localhost:8501
```
Full experiment (1800 runs; ~5 min data+train, ~22 min evaluation with stress tests on 8 worker processes):
`python tasks.py all` (or `make all`). Every `make` target has a `python tasks.py <target>` twin, so `make` is optional
(Windows friendly). Tests and lint: `python tasks.py lint test`.

## Results (test split, evaluated once — SIMULATED)
| System | Recall (fault+attack) | False alarms / h (normal) | Attack-vs-fault macro-F1 | Benign → "attack" |
|---|---|---|---|---|
| Timing-only IDS | 0.269 | 0.00 | 0.596 | 9.7 % |
| ML-only (raw windows, no physics) | 0.672 | 2.04 | 0.664 | 2.6 % |
| Physics-only (residuals + rules) | 0.853 | 0.29 | 0.610 | 16.8 % |
| **CAN-Guard** (physics + random forest) | **0.853** | **0.29** | **0.771** | **0.3 %** |

- Event precision 0.98; median time to detect 0.21 s (95th pct 11.7 s); false-alarm budget 1 event/h.
- Culprit localisation (single-target scenarios): top-1 0.766, top-3 0.942, suspect-set 0.922.
- Attacker levels (recall): A1 0.93, A2 0.87, A3 1.00. Timing-only catches all A1, flooding and suspension but only
  0.23 of A2. Pre-registered hypotheses and outcomes: [`docs/design/07_evaluation_plan.md`](docs/design/07_evaluation_plan.md) §8.

All numbers above are copied from [`docs/results/results_summary.md`](docs/results/results_summary.md), which
`make eval` regenerates; each claim is mapped to its artifact in [`docs/project/CLAIM_LEDGER.md`](docs/project/CLAIM_LEDGER.md).

## Limitations (read these)
- **Simulated data, and the detector shares the simulator's physics family** — numbers will look better than on a real
  car. Nothing here is validated on a vehicle.
- **Model error is the big one:** a 3–6 % tyre-radius or 2 % final-drive mismatch raises false alarms from 0.29/h to
  16–117/h, and doubling sensor noise gives 23/h. A real deployment needs per-vehicle calibration.
- **Stealth:** our A3 attacker was caught (14/14) because it ignores pedals and tyre slip. A stronger A3+ that spoofs
  pedals consistently with the detector's own model is still flagged, but only 43 % of those scenarios are called
  *attack* (the rest look like faults). An attacker controlling every related signal can defeat physics checks — an
  inherent limit also stated in prior work.
- **Attack vs fault is hard for slow attacks:** only 13 % of ramp attacks end up classified *attack* (detected ones
  mostly look like sensor drift); A2 attacks overall are called *attack* only 62 % of the time.
- **Missing the WheelSpeeds message** drops recall to 0.20. Noise-increase faults are detected only 36 % of the time.

Full list: [`docs/design/08_limitations_and_ethics.md`](docs/design/08_limitations_and_ethics.md).

## Repository map
```
configs/        vehicle, CAN messages (+ generated DBC), scenarios, experiment (splits, seeds, budget, models)
src/canguard/   simulator/ can_layer/ physics/ scenarios/ detect/ classify/ eval/ pipeline.py infer.py
app/            Streamlit dashboard (replay, live virtual-CAN stream, benign demo)
scripts/        plots, Phase-4 false-alarm gate, audit checks
tests/          unit + integration tests (physics equations, CAN round trip, splits, metrics, dashboard)
docs/           README (index) · design/ 00-09 · project/ progress, decisions, audit, claims · guides/ · results/
```

## Reproducibility
- Everything is seeded; split seeds come from disjoint ranges (train 10000+, val 20000+, test 31000+).
- A run is fully determined by its `spec.json`; `manifest.csv` stores a content hash of its frames
  (full-profile frames are regenerated on demand instead of stored, see DECISIONS D-029).
- Detector thresholds are calibrated on validation normal runs only; the test split was evaluated once (D-037/D-038).
- Pinned dependencies: `requirements-lock.txt` (Python 3.15 on Windows); `pyproject.toml` lower bounds for CI.

## Ethics
Attack code only manipulates frames of our own simulator for an in-memory table or `python-can`'s *virtual* bus. It
contains no real-vehicle IDs, no exploit for any product and no code that transmits on physical interfaces. Do not
connect it to a real vehicle bus. See [`docs/design/08_limitations_and_ethics.md`](docs/design/08_limitations_and_ethics.md).

## Future work (hardware)
Listen-only CAN adapter, SocketCAN/vendor interface, DBC mapping (e.g. opendbc), recalibration on real logs, C port of
residuals + CUSUM + a depth-6 tree: [`docs/design/09_hardware_vision.md`](docs/design/09_hardware_vision.md). Not a certified
product (ISO 26262 / ISO/SAE 21434 context in that doc).

## License
MIT (the author may change it). Demo walkthrough: [`docs/guides/demo_script.md`](docs/guides/demo_script.md).
