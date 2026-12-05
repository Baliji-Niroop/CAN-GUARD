<!-- nav -->
[Docs index](../README.md) · [← 04_vehicle_model_spec](04_vehicle_model_spec.md) · [06_detection_classification_design →](06_detection_classification_design.md)

# 05 — Threat and fault model

## 1. System and assets
Asset: integrity of the five monitored CAN messages (0x0A0, 0x0C0, 0x110, 0x120, 0x130) on one simulated
powertrain/chassis bus. Consumers (ABS/ESC, engine control, cluster) would act on these values.
Defender: a passive monitor on the same bus (CAN-Guard). It can read every frame and timestamps; it cannot block.

## 2. Attacker capability levels

| Level | Name | Capabilities | Constraints / tell-tales | CAN-Guard expectation |
|---|---|---|---|---|
| **A1** | Naive injector | Can transmit arbitrary frames on a target ID (e.g. via OBD dongle). Does not know counter/CRC scheme or period. | Genuine sender keeps transmitting → doubled rate on the ID, counter discontinuities, CRC failures, conflicting values. | Caught by timing/counter/CRC checks alone. |
| **A2** | Protocol-aware | Correct counters, CRC and period; replaces genuine content (compromised sending ECU, or gateway rewriting, or genuine sender silenced). Spoofs **one or a few** signals with no physical consistency. | Timing clean. Physics relations involving the spoofed signal break. | Main target: physics residuals. |
| **A3** | Physics-aware stealth | As A2, plus spoofs **multiple signals coherently** (wheel speeds, RPM, a_x, optionally yaw) along a plausible fake trajectory. | Only relations to signals it does *not* control (e.g. steering, pedals, signals on other messages left genuine) can break. | Expected to partially evade. Quantified in §9 of `07`. |

A3 in this project controls `WheelSpeeds`, `EngineData` and `Dynamics.accel_x` consistently with a fake speed
profile (e.g. fake deceleration to 0); it leaves `Pedals` and `Steering` genuine, and its fake yaw rate is computed
from the fake speed and the genuine steering. This is a *deliberately strong* but bounded attacker (D-014).

## 3. Attack families (randomised parameters, duration 2–60 s, random start)

| Family id | Description | Levels | Typical targets |
|---|---|---|---|
| `fixed_value` | value pinned to a constant (e.g. speed 0) | A1, A2 | any analog signal |
| `constant_offset` | value + constant offset | A1, A2 | any analog signal |
| `ramp` | slow drift from true value toward a target over the duration | A2 | wheel speed, rpm, yaw |
| `step` | sudden jump then hold relative to true (step of offset) | A1, A2 | any analog signal |
| `replay` | replays an earlier window (same run or another run) of the target message, counters re-written in A2 | A1, A2 | any message |
| `flooding` | extra frames on an ID at 2–10× the period (timing disruption, high-priority ID optional) | A1 | any message |
| `suspension` | target message goes silent while others continue | A2 (sender silenced) | any message |
| `coordinated` | multi-signal coherent fake trajectory | A3 | WheelSpeeds + EngineData + accel_x (+ yaw) |

Parameter ranges are in `configs/scenarios.yaml`; they are deliberately wide to avoid a classifier learning a
fixed spoof value (shortcut check in the audit).

## 4. Fault families (affect the sensor reading; counters/CRC/timing normal unless stated)

| Family id | Physical cause | Model |
|---|---|---|
| `stuck_at` | frozen sensor / ECU holding last value | value held at the value at onset (plus tiny noise sometimes absent → exact repeat) |
| `dropout` | open circuit, lost sensor | value → 0 (or sensor-specific default) with intermittent recovery; variant: frames missing |
| `noise_increase` | EMI, degraded shielding | noise σ × 5–30, onset ramps over 0.5–3 s |
| `drift` | calibration degradation, temperature | additive drift growing slowly (exponential-ish with random-walk component) |
| `intermittent_spikes` | loose connector | Poisson spikes / short drops of random amplitude, rate 0.5–5 Hz |
| `scale_error` | wrong gain (e.g. tone-ring damage, wrong calibration) | value × (1 ± 3–25 %), onset soft |
| `saturation` | short-circuit to supply / ground | value jumps to sensor min or max with a short transient |
| `gain_offset` | combined gain + offset change (sensor ageing) | value·(1+g)+o with slow onset |

Faults are physically messy: soft onsets (0.2–3 s), stochastic amplitude, possible temperature-like slow variation.

## 5. Benign look-alikes
`tyre_radius_change`, `payload_change`, `abs_braking`, `clutch_slip`, `speed_bump`, `frame_loss`, `low_mu_spin`
(model in `04` §3.6). Requirement: they must **not** be classified as `attack`; an `info`-level alarm classified
`benign_disturbance` is acceptable.

## 6. Labels
Each run has `labels.json`:
```json
{"run_id": "...", "seed": 123, "cycle": "city_stop_go", "duration_s": 240.0, "config_hash": "...",
 "scenarios": [{"class": "attack", "family": "ramp", "targets": ["whl_spd_rl"], "start": 81.2, "end": 104.9,
                "attacker_level": "A2", "params": {"target_value": 12.0}}]}
```
`class ∈ {fault, attack, benign}` (a run with an empty list is `normal`). Compound runs hold several scenarios
(e.g. a fault then a later attack), non-overlapping in time. `manifest.csv` lists one row per scenario plus one row
per normal run.

## 7. Out of scope
Physical-layer attacks (bus-off/error-frame attacks on transceivers), attacks on the monitor itself, multi-bus
gateways, V2X, real ECUs. Responsible-use statement in `08`.
