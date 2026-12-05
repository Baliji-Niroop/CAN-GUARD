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

## Ethics and responsible use
- **Defensive research only.** Attack code produces synthetic values/frames for a simulator and a `python-can`
  *virtual* bus. It contains no real-vehicle IDs from commercial DBCs, no exploit for any product, no OBD/UDS
  tooling, and no code to send frames on physical interfaces.
- Do not connect this software to a vehicle's bus for transmission. Monitoring real vehicles requires the owner's
  permission and, on public roads, must never interfere with vehicle operation.
- All performance numbers are labelled SIMULATED; please keep that label when citing them.
- Related work is cited only after verification; physics-based CAN IDS is prior art and is credited as such.
