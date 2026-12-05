<!-- nav -->
[Docs index](../README.md) · [← 00_project_brief](00_project_brief.md) · [02_research_analysis →](02_research_analysis.md)

# 01 — Problem statement

## Plain language
Inside a car, the engine, brake, steering and dashboard computers talk over a shared network called the CAN bus.
It was designed decades ago with no authentication: any device on the bus, such as a compromised infotainment unit
or a cheap OBD dongle, can send a fake message such as "speed is 0", and the other computers believe it.

Separately, sensors fail. A wheel-speed sensor can freeze, a connector can loosen, a wire can pick up noise.

Both problems look identical on the bus: a number that does not make sense. Most detectors only say "anomaly".
But the correct response differs completely: a **cyberattack** needs a security response, a **sensor fault** needs
a workshop visit. CAN-Guard answers: *when a signal looks wrong, is it being lied about or is it broken, and which
signal is it?*

It works because a moving car obeys physics: wheel speeds, engine RPM, gear, steering, yaw rate and acceleration
must agree with each other. CAN-Guard checks that agreement and then studies how the disagreement behaves over
time, since broken sensors fail in messy, physical ways while spoofed values tend to be clean, abrupt, repeated or
timing-inconsistent.

## Formal statement

**Signals.** Let the monitored signal set be
S = {`whl_spd_fl`, `whl_spd_fr`, `whl_spd_rl`, `whl_spd_rr`, `eng_rpm`, `gear`, `clutch_sw`, `throttle_pct`,
`brake_press`, `steer_angle`, `accel_x`, `yaw_rate`} (units in `04_vehicle_model_spec.md`).

**Input.** A stream of CAN frames f_k = (t_send, t_recv, id, data[8]) on message IDs M = {0x0A0, 0x0C0, 0x110,
0x120, 0x130}. Decoding yields, per message, signal values, a 4-bit rolling counter and an 8-bit CRC. The detector
consumes (a) the decoded signal vector x(t) ∈ ℝ^|S| resampled on a 100 Hz grid with last-value hold, and
(b) per-message timing metadata: inter-arrival times, counter continuity, CRC validity, duplicates.

**Output.** A set of events E = {e_j}, each with:
- onset time t_on, end time t_off;
- label y_j ∈ {`normal`, `fault`, `attack`, `benign_disturbance`} (`normal` for an event = false alarm;
  `benign_disturbance` may be shown as normal in the dashboard but is evaluated separately);
- a ranked suspect list (signal, score) and, when signals are indistinguishable, a suspect **set**;
- a confidence c_j ∈ [0, 1] (calibrated class probability);
- a plain-language explanation string.

**Constraints.** Causal (streaming) operation must be possible: every feature at time t uses only data up to
t + the event-closing delay. Thresholds are calibrated on validation normal runs to a false-alarm budget
(defined in `07_evaluation_plan.md`). The same code runs in batch (offline parquet) and streaming (virtual bus).

**Out of scope.** Real vehicles, real ECUs, actuating responses, certified safety functions.
