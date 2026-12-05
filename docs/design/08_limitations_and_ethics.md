<!-- nav -->
[Docs index](../README.md) · [← 07_evaluation_plan](07_evaluation_plan.md) · [09_hardware_vision →](09_hardware_vision.md)

# 08 — Limitations and ethics

## Limitations
1. **Simulated data only.** The vehicle, sensors, CAN traffic, faults and attacks all come from our own models.
   Real vehicles have unmodelled effects (suspension pitch on the IMU, road grade, tyre wear, temperature,
   ECU-internal filtering, gateway latency, proprietary signal definitions). Results do not transfer automatically.
2. **Parameter assumptions.** The hatchback parameters and noise levels are plausible guesses (D-010, D-012), not
   measurements. The parameter-mismatch experiment estimates sensitivity but cannot remove the gap.
3. **Flat road by default.** Grade would bias `speed_accel` and `pedal_accel` (≈0.098 m/s² per 1 % grade) (D-011).
4. **Self-consistency risk.** The detector uses the same physics family as the simulator. Physics checks will look
   better on simulated data than on a real car. The mismatch and noise sweeps partially probe this.
5. **Stealth attackers (A3).** An attacker who controls every signal entering a relation can satisfy it. CAN-Guard
   can only catch A3 through relations to signals it does not control (here steering and pedals). This is an
   inherent limit of physics-based detection, also stated by prior work (CARdea, Tyree et al.).
6. **Fault vs attack is not always decidable.** A spoof that imitates a fault signature (e.g. "stuck-at" made by an
   attacker) is indistinguishable by construction. Our labels make the families separable only statistically.
7. **Counter/CRC are illustrative**, not AUTOSAR E2E or SecOC; they give no cryptographic protection.
8. **Single bus, five messages,** passive monitor; no actuation response; no certification (ISO 26262 / ISO/SAE 21434).
9. **Measured fragility (test split, `docs/results/`):** parameter mismatch of 3–6 % tyre radius or 2 % final drive
   raises false alarms to 16–117 /h; sensor noise ×2 gives 23 /h (calibrated at ×1). Missing the WheelSpeeds message
   drops recall to 0.20. Noise-increase faults: recall 0.36. Ramp attacks: 13 % classified attack.
10. **Stealth results in numbers:** A3 (pedals/slip ignored) recall 1.00; A3+ (pedals spoofed with the detector's
   own model, slip modelled) recall 1.00 but only 43 % classified attack and slower (median 1.7 s). Residual detection
   of A3+ fires mainly `pedal_accel` and `engine_wheel` (`stealth_analysis.csv`); that it comes from transients
   (gear/clutch states, onset/offset) is a hypothesis — UNVERIFIED.
11. **Single-wheel tyre change** (e.g. spare wheel) is physically identical to a `scale_error` fault and is not
   modelled as benign (D-018). `at_limit_frac` counts resting 0 % throttle / 0 bar brake as "at limit" (audit note).

## Ethics and responsible use
- **Defensive research only.** Attack code produces synthetic values/frames for a simulator and a `python-can`
  *virtual* bus. It contains no real-vehicle IDs from commercial DBCs, no exploit for any product, no OBD/UDS
  tooling, and no code to send frames on physical interfaces.
- Do not connect this software to a vehicle's bus for transmission. Monitoring real vehicles requires the owner's
  permission and, on public roads, must never interfere with vehicle operation.
- All performance numbers are labelled SIMULATED; please keep that label when citing them.
- Related work is cited only after verification; physics-based CAN IDS is prior art and is credited as such.
