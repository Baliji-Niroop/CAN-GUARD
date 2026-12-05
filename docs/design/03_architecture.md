<!-- nav -->
[Docs index](../README.md) · [← 02_research_analysis](02_research_analysis.md) · [04_vehicle_model_spec →](04_vehicle_model_spec.md)

# 03 — Architecture

## Components

| Module | Responsibility | Key interface |
|---|---|---|
| `simulator` | Vehicle model, driver model, driving-cycle generator, benign disturbances, sensor model | `simulate(cycle_cfg, vehicle_cfg, seed) -> SimRun` (ground-truth + measured signals @100 Hz) |
| `scenarios` | Fault / attack / benign injectors, labeler | `apply_scenarios(run, specs, rng) -> (signals, frame_ops, labels)` |
| `can_layer` | DBC generation, vectorised encoder/decoder, counters + CRC, scheduler with jitter/loss, virtual-bus streamer | `schedule_frames(signals, msg_cfg, rng) -> FrameTable`; `decode(FrameTable) -> DecodedRun` |
| `physics` | Check definitions, residuals, noise normalisation, signature matrix | `compute_residuals(decoded, vehicle_cfg) -> Residuals`; `rank_culprits(residual_pattern) -> Suspects` |
| `detect` | EWMA/CUSUM, timing checks, event segmentation | `detect(residuals, timing, thresholds) -> list[Event]` |
| `classify` | Event features, rules, decision tree / random forest, baselines, explanations | `featurize(event, ...) -> dict`; `Classifier.predict_proba` |
| `eval` | Splits, matching events to labels, metrics, ablations, stress tests, report | `python -m canguard.pipeline eval` |
| `pipeline.py` | CLI orchestration of profiles (`quick`, `full`) | `data`, `train`, `eval`, `all` |
| `app/dashboard.py` | Streamlit replay + stream modes | reads runs from `data/<profile>/` and models from `artifacts/` |

## Data flow

```mermaid
flowchart LR
  subgraph SIM[simulator]
    C[driving cycle generator] --> D[driver + vehicle model]
    D --> GT[ground-truth signals 100 Hz]
    GT --> SM[sensor model: noise, bias, quantisation]
    B[benign disturbances] --> D
  end
  SM --> INJ[scenario injectors: faults on sensors, attacks on frames]
  INJ --> LBL[(labels.json)]
  INJ --> SCH[CAN scheduler: periods, jitter, loss, counters, CRC]
  SCH --> FT[(frames.parquet)]
  SCH -. stream mode .-> VB[python-can virtual bus]
  VB --> DEC
  FT --> DEC[decoder + 100 Hz resampler + timing stats]
  DEC --> RES[physics residuals + z-normalisation]
  DEC --> TIM[timing / counter / CRC checks]
  RES --> DET[EWMA + CUSUM]
  TIM --> DET
  DET --> SEG[event segmentation]
  SEG --> CUL[culprit engine: signature matrix]
  SEG --> FEAT[event features]
  CUL --> FEAT
  FEAT --> CLS[classifier: rules / tree / forest]
  CLS --> EXP[explanation generator]
  EXP --> OUT[verdict, suspects, confidence, text]
  LBL --> EVAL[evaluation + reports]
  OUT --> EVAL
  OUT --> DASH[dashboard]
```

## Where injections happen (important for honesty)
- **Faults** modify the *sensor reading* before encoding (a broken sensor still reports through a healthy ECU, so
  counters/CRC/timing stay correct). Exception: the `dropout` fault may also drop frames (ECU loses the sensor and
  stops sending / sends zeros).
- **Attacks** modify the *frame stream*:
  A1 adds extra frames with stale counters / wrong CRC beside the genuine ones;
  A2 replaces the genuine frame content with correct counter, CRC and period (models a compromised sender or a
  gateway rewriting traffic); A3 is A2 applied coherently to several signals following a fake trajectory.
  `flooding` and `suspension` act on timing only.
- **Benign disturbances** change the *vehicle physics or the bus* (tyre radius, payload, ABS, clutch slip,
  speed bump, low-μ spin, natural frame loss) — they are part of the world, not of the sensor or attacker.

## Batch vs streaming share code
The scheduler produces a `FrameTable` (columns `t_send, t_recv, can_id, data[0..7], is_injected`). Batch mode writes
it to parquet. Stream mode iterates the same table and sends each row with `can.Message` over a `virtual` bus; the
receiver accumulates `can.Message` objects back into a `FrameTable`. Both paths then call the same `decode()`.
A test asserts equality of the decoded signals from both paths. The encoder is vectorised numpy bit packing; a
test checks bit-exact equality with `cantools` encoding of the generated DBC.

## Config flow
`configs/*.yaml` → pydantic models in `canguard.utils.config` → passed explicitly to each module (no globals).
`experiment.yaml` holds seeds, split sizes, thresholds and model hyper-parameters, plus profiles `quick` and `full`.
Every run records the seed and config hash in its label file.

## Storage layout
```
data/<profile>/runs/<run_id>/signals_truth.parquet   (optional, ground truth for debugging)
data/<profile>/runs/<run_id>/frames.parquet
data/<profile>/runs/<run_id>/labels.json
data/<profile>/manifest.csv
artifacts/<profile>/  calibration.json, models (*.joblib), events.parquet
docs/results/          auto-generated tables (md, csv) and figures (png)
```
