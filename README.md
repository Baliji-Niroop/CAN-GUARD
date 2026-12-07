# CAN-Guard

A B.Tech-level project: detect suspicious signals on a (simulated) in-vehicle CAN bus and decide whether each one is
**normal**, a **sensor fault**, or a **cyberattack**, naming the suspect signal.

> **SIMULATED DATA ONLY.** All signals, attacks, faults and results come from the simulator in this repository.
> Nothing was run on a real car. Defensive research only.

## Idea in four lines
1. A moving car obeys physics: wheel speeds, engine RPM, gear, steering, yaw rate and acceleration must agree.
2. CAN-Guard computes 7 physics checks. A check that disagrees for long enough raises an *event* (EWMA + CUSUM).
3. A small random forest looks at how the event behaves (sudden or slow, noisy or flat, bad CRC or clean) and labels
   it `fault` or `attack`; look-alikes such as ABS braking are labelled `benign_disturbance`.
4. A signature matrix names the most likely culprit signal.

Physics-based CAN intrusion detection already exists in the literature. This project is a small, reproducible
implementation with an honest evaluation, not a new invention.

## Pipeline
```mermaid
flowchart LR
  SIM[Vehicle simulator] --> INJ[Fault and attack injection]
  INJ --> CAN[CAN layer: DBC, counter, CRC]
  CAN --> PHY[7 physics checks]
  PHY --> DET[EWMA + CUSUM events]
  DET --> CLS[Random forest: fault / attack / benign]
  DET --> CUL[Culprit signal]
  CLS --> OUT[Verdict + suspect + explanation]
  CUL --> OUT
```

## Run it
```powershell
python -m venv .venv
.venv\Scripts\python tasks.py setup      # install dependencies
.venv\Scripts\python tasks.py quick      # tiny dataset, about 20 s
.venv\Scripts\python tasks.py all        # full dataset: 700 drives, about 2 min
.venv\Scripts\python tasks.py dashboard  # Streamlit app at http://localhost:8501
.venv\Scripts\python tasks.py lint test
```
Works on Python 3.12 and 3.15.

## Scope
| Part | What it contains |
|---|---|
| Driving cycles | `city_stop_go`, `highway` |
| Attacks | fixed value, constant offset, step, replay (naive A1 and protocol-aware A2 attacker) |
| Faults | stuck-at, dropout, noise increase, drift |
| Benign look-alikes | tyre change, payload change, ABS braking, clutch slip, speed bump, frame loss, wheel spin |
| Systems compared | timing-only IDS, physics + rules, physics + decision tree, physics + random forest |
| Dashboard | Investigate a drive, Results |

## Results (test split, SIMULATED)
| System | Recall | False alarms / h | Attack-vs-fault macro-F1 |
|---|---|---|---|
| Timing-only IDS | 0.31 | 0.00 | 0.46 |
| Physics + rules | 0.89 | 0.00 | 0.53 |
| Physics + decision tree | 0.89 | 0.00 | 0.76 |
| **Physics + random forest** | **0.89** | **0.00** | **0.92** |

Numbers come from `docs/results/main_results.csv`. The test split has 34 attack and 37 fault scenarios and 1.19 h of
normal driving, so differences of a few percent are not meaningful. Read the limits in [docs/REPORT.md](docs/REPORT.md).

## Documents
- [docs/REPORT.md](docs/REPORT.md): project report (problem, method, experiments, results, limits).
- [docs/VIVA_QA.md](docs/VIVA_QA.md): likely viva questions with answers.
- [docs/project/PROGRESS.md](docs/project/PROGRESS.md): short status log.

## Repository map
```
configs/        vehicle, CAN messages, scenarios, experiment settings
src/canguard/   simulator/ can_layer/ physics/ scenarios/ detect/ classify/ eval/ pipeline.py
app/            Streamlit dashboard (2 pages)
tests/          unit and integration tests
docs/           report, viva Q&A, results
```

## Ethics
Attack code only edits frames of this simulator (an in-memory table or python-can's *virtual* bus). It has no real
vehicle IDs and no code that transmits on a physical interface. Do not connect it to a real vehicle.

MIT licence.
