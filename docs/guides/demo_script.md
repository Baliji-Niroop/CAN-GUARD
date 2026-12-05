<!-- nav -->
[Docs index](../README.md)

# CAN-Guard — 3-minute demo script

> Everything shown is **SIMULATED DATA**. Say this out loud at the start.

**Setup (before the demo):** `make quick` (or `python tasks.py quick`), then `make dashboard`
(`python tasks.py dashboard`). Use the `full` profile in the sidebar if you have run `make all`.

## 0:00 – 0:30 · The problem
- "Cars' computers talk over CAN. CAN has no sender authentication, so a dongle can claim *speed = 0*.
  Sensors also break. On the bus both look like *a number that doesn't make sense*."
- "CAN-Guard asks: is this signal **lying** or **broken**, and **which** signal is it?"
- Point at the red banner: simulated data, defensive research only.

## 0:30 – 1:15 · Replay an attack
1. Sidebar → **Replay**, filter family **constant_offset** (or **fixed_value**), pick a run.
2. Signals panel: the light shading is the ground truth window, the dark shading is CAN-Guard's detection.
3. Residual heatmap: show which physics checks light up (e.g. `wheel_rear_lr`, `wheel_axle`).
4. Event card: read the explanation sentence; point at the culprit ranking bar chart.
   "Physics says the rear-right wheel disagrees with the other three and with the yaw-rate sensor."

## 1:15 – 1:45 · Replay a sensor fault
1. Filter **stuck_at** or **noise_increase**.
2. "Same checks fire, but the evidence differs: a frozen value, or noisy residuals, with clean counters and timing
   → *sensor fault*, i.e. a workshop visit, not a security incident."

## 1:45 – 2:20 · Benign look-alikes
1. Sidebar → **Benign look-alike demo** → `tyre_radius_change`, then `abs_braking`.
2. "Physics changes here too — but these are not attacks. The goal is *no attack alarm*; an info-level
   'benign' event is acceptable."

## 2:20 – 2:50 · Live stream on a virtual CAN bus
1. Sidebar → **Stream (virtual CAN)**; trigger `constant_offset (A2 attack)` on `whl_spd_rl` at 40 s; speed ×10.
2. Watch frames arrive over `python-can`'s virtual interface and the event appear in real time.

## 2:50 – 3:00 · Honesty slide
- "Physics-based CAN IDS is not new (SAID, Intel's patent). Our contribution is an open, reproducible
  attack-vs-fault pipeline with benign look-alikes and an honest stealth analysis: an attacker who keeps the
  related signals consistent (A3+) is still flagged, but mostly mis-labelled as a fault — and an attacker who
  controls *every* related signal can beat physics checks. Numbers: `docs/results/results_summary.md`."
