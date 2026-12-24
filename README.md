# CAN-Guard

[![ci](https://github.com/Baliji-Niroop/CAN-GUARD/actions/workflows/ci.yml/badge.svg)](https://github.com/Baliji-Niroop/CAN-GUARD/actions/workflows/ci.yml)

**Physics-based detection of sensor faults and cyberattacks on a simulated in-vehicle CAN bus.**
When a signal looks wrong, CAN-Guard decides whether it is a **sensor fault**, an **attack**, or a harmless driving
effect, and names the suspect signal.

> **Simulated data only.** Every signal, attack, fault and result comes from the simulator in this repository.
> Nothing was run on a real vehicle. Defensive research.

![CAN-Guard dashboard: a simulated attack on engine speed, identified correctly](docs/images/dashboard.png)

*A simulated drive: the engine speed signal is forged, and CAN-Guard labels it an attack.*

## Why
The CAN bus inside a car has no sender authentication, so a compromised unit can send a believable fake value such
as "speed = 0". Sensors also fail. Both look like a number that makes no sense, but the response differs: an attack
needs a security response, a fault needs a repair. CAN-Guard answers *is it lying or broken, and which signal?*

## How it works
A moving car obeys physics, so its signals must agree with each other.

1. **7 physics checks** compare signals that must agree (wheel speeds, engine RPM vs gear and wheel speed, speed vs
   acceleration, steering vs yaw rate, pedals vs acceleration).
2. **EWMA + CUSUM** turn lasting disagreement into an *event*. The threshold is calibrated on normal drives to stay
   within 1 false alarm per hour.
3. A **random forest** reads how the event behaves (sudden or slow, noisy or flat, bad CRC, replayed) and labels it
   `fault`, `attack` or `benign_disturbance`.
4. A **signature matrix** ranks which signal most likely caused the failing checks.

```mermaid
flowchart LR
  SIM[Vehicle simulator] --> INJ[Fault and attack injection]
  INJ --> CAN[CAN layer: DBC, counter, CRC]
  CAN --> PHY[7 physics checks]
  PHY --> DET[EWMA + CUSUM events]
  DET --> CLS[Random forest]
  DET --> CUL[Culprit signal]
  CLS --> OUT[Verdict + suspect + explanation]
  CUL --> OUT
```

Physics-based CAN intrusion detection already exists in the literature. This project is a small, reproducible
implementation with an honest evaluation, not a new invention.

## Results
Held-out test drives, simulated ([`docs/results/main_results.csv`](docs/results/main_results.csv), full tables in
[`results_summary.md`](docs/results/results_summary.md)):

| System | Recall | False alarms / h | Attack-vs-fault macro-F1 |
|---|---|---|---|
| Timing-only IDS (counter, CRC) | 0.31 | 0.00 | 0.46 |
| Physics + hand-written rules | 0.89 | 0.00 | 0.53 |
| Physics + decision tree | 0.89 | 0.00 | 0.76 |
| **Physics + random forest** | **0.89** | **0.00** | **0.92** |

- Physics finds what a timing-only IDS cannot: a protocol-aware attacker sends correct counters and CRC.
- The classifier is what separates attacks from faults (0.53 with rules, 0.92 with the forest).
- None of the 199 benign test events (ABS braking, tyre change, ...) was called an attack.
- Weakest: stuck-at faults (60 % detected) and slow detection of drift and noise (5 to 7 s).
- The correct culprit signal is ranked first in 77 % of detected single-signal scenarios.

<img src="docs/results/confusion_canguard_rf.png" alt="Confusion matrix of the random forest on test events" width="420">

**Read the limits before quoting these numbers.** The test split has about 34 attack and 37 fault scenarios and
1.19 h of normal driving, with no confidence intervals. The detector shares the simulator's physics family, so a real
car would be harder. See [docs/REPORT.md](docs/REPORT.md).

## Scope
| Part | Contents |
|---|---|
| Driving cycles | city stop-and-go, highway |
| Attacks | fixed value, constant offset, step, replay (naive A1 and protocol-aware A2 attacker) |
| Faults | stuck-at, dropout, noise increase, drift |
| Benign look-alikes | tyre change, payload change, ABS braking, clutch slip, speed bump, frame loss, wheel spin |
| Dataset | 700 simulated drives (100 normal, 600 with a scenario), split 60 / 20 / 20 |
| Dashboard | Streamlit: investigate a drive, view results |

## Engineering notes
- **CAN layer:** 5 messages, DBC file, 4-bit rolling counter and CRC-8; encoding is tested bit-exact against
  `cantools`, and a `python-can` virtual-bus round trip is tested against the batch decoder.
- **Deterministic data:** every drive is rebuilt from its spec and seed; tests check identical frames on rebuild.
- **No leakage:** split seeds come from disjoint ranges; thresholds and model settings use validation data only; a
  test checks that test labels cannot influence training.
- **Tests:** 87 tests (pytest) cover physics equations, the CAN codec, injectors, metrics, classifier inference and
  every dashboard page. CI (GitHub Actions) runs lint, the quick pipeline and the tests on Linux and
  Windows for every change; a macOS run can be started by hand.

## Run it
Needs Python 3.11 or newer (developed and tested on 3.12, Windows).

```powershell
git clone https://github.com/Baliji-Niroop/CAN-GUARD.git
cd CAN-GUARD
python -m venv .venv
.venv\Scripts\python tasks.py setup       # install pinned dependencies
.venv\Scripts\python tasks.py all         # simulate, train, evaluate: about 2 min
.venv\Scripts\python tasks.py dashboard   # http://localhost:8501
.venv\Scripts\python tasks.py lint test
```
On Windows, `run.bat` does the setup, the full run and the dashboard in one go. On Linux or macOS, use
`.venv/bin/python` in place of `.venv\Scripts\python`. `python tasks.py quick` builds a tiny dataset in about 20 s.

## Repository
```
configs/        vehicle, CAN messages (and DBC), scenarios, experiment settings
src/canguard/   simulator/ can_layer/ physics/ scenarios/ detect/ classify/ eval/ pipeline.py infer.py
app/            Streamlit dashboard
tests/          unit and integration tests
docs/           GUIDE.md, REPORT.md, results/ (generated tables and figures)
.github/        CI workflow (lint, quick pipeline, tests on Linux and Windows, macOS on demand)
```

## Documents
Read in this order:
1. [docs/GUIDE.md](docs/GUIDE.md): learning guide, every stage explained with pointers to the code.
2. [docs/REPORT.md](docs/REPORT.md): problem, method, experiments, results, limits.
3. [docs/results/results_summary.md](docs/results/results_summary.md): the generated result tables behind every number.

## Ethics
Attack code only edits frames of this simulator (an in-memory table or `python-can`'s *virtual* bus). It has no real
vehicle IDs and no code that transmits on a physical interface. Do not connect it to a real vehicle.

## Licence
MIT.
