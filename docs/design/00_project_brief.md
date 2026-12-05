<!-- nav -->
[Docs index](../README.md) · [01_problem_statement →](01_problem_statement.md)

# 00 — Project brief

**Name:** CAN-Guard
**One line:** software that watches in-vehicle CAN bus signals, checks them against vehicle physics, and decides
whether a suspicious signal is **normal**, a **sensor fault**, or a **cyberattack**, and names the **suspect signal**.

> All data in this project is **SIMULATED**. Nothing here has been run on, or validated against, a real vehicle.

## Why
CAN has no sender authentication, so a compromised node can publish false values that other ECUs trust.
Independently, sensors break. Both show up on the bus as "a number that doesn't make sense", but the right
response differs: security incident vs. workshop visit. Most detectors only say "anomaly".

## What CAN-Guard does
1. Simulates a generic Indian 5-speed manual FWD hatchback driving realistic cycles (city stop-and-go, arterial,
   highway, WLTC-like) with sensor noise and benign disturbances.
2. Encodes signals into 11-bit CAN frames (DBC, counters, CRC, jitter) and streams them on a `python-can`
   virtual bus or produces identical frames offline.
3. Injects labeled faults, attacks (three attacker levels A1/A2/A3) and benign look-alikes.
4. Computes physics-consistency residuals (wheel agreement, engine-to-wheel, speed-to-acceleration,
   steering-to-yaw, pedal-to-response) plus timing/counter checks, detects events with CUSUM, localizes the
   culprit via a signal-by-check signature matrix, and classifies each event (rules / decision tree / random forest).
5. Evaluates honestly: run-level splits, held-out families, ablations, missing-signal, noise and model-mismatch
   stress tests, and an explicit stealth (A3) failure analysis.

## Contribution (honest)
Physics/plausibility-based CAN intrusion detection already exists (see `02_research_analysis.md`). CAN-Guard does
**not** claim to invent it. It contributes: an open, reproducible end-to-end implementation; explicit
attack-vs-fault discrimination including benign look-alikes; culprit localization; a tiered attacker model with a
stealth-failure analysis; missing-signal robustness tests; an ablation of physics vs ML; Indian-driving flavour.

## Non-goals
No real-vehicle attacks, no exploit tooling, no hardware in v1, no deep-learning arms race, no certified product.

## Deliverables
Code (`src/canguard`), configs, generated datasets (gitignored), `docs/results/` (auto-generated), Streamlit
dashboard, README, audit report.
