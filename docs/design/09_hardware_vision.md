<!-- nav -->
[Docs index](../README.md) · [← 08_limitations_and_ethics](08_limitations_and_ethics.md)

# 09 — Hardware vision (future work, not implemented)

> Not a certified product. Nothing here has been built or tested on hardware.

## 1. Path to a real bus (listen-only)
1. **Adapter:** a CAN/CAN-FD USB adapter supported by `python-can` (e.g. SocketCAN-compatible on Linux,
   vendor drivers on Windows) configured **listen-only** so the monitor can never transmit or ACK.
2. **Interface:** swap `python-can`'s `virtual` interface for `socketcan` (Linux) or a vendor interface; the receiver
   already produces the same `FrameTable` as the virtual bus.
3. **Signal definitions:** obtain the DBC for the target car (OEM documentation, or community references such as
   opendbc for supported models), map real signal names to CAN-Guard's canonical names in a YAML adapter.
4. **Calibration:** record ≥ several hours of normal driving to estimate residual noise σ per speed bin and
   recalibrate thresholds for the false-alarm budget; re-identify vehicle parameters (tyre radius from GPS/wheel speed,
   gear ratios from rpm/speed clusters).
5. **Sanity check before detection claims:** engine-to-wheel and steering-to-yaw relations on the real logs.

## 2. Latency budget (target, unverified)
| Stage | Budget |
|---|---|
| Frame receive + decode | < 1 ms per frame batch |
| Residual + CUSUM update (100 Hz) | < 2 ms per tick |
| Event close delay (by design) | 1 s |
| Classification + explanation per event | < 10 ms |
The runtime measurement in `docs/results/` (desktop CPU, Python) is only indicative.

## 3. Embedded port considerations
- Residuals, EWMA/CUSUM, and a depth-6 decision tree are fixed-size arithmetic: portable to C on an automotive MCU.
- Replace the random forest with the decision tree, or quantise; avoid dynamic allocation; fixed-point scaling.
- Timing checks need hardware timestamps from the CAN controller.
- Isolation: the monitor must be a separate partition so it cannot interfere with safety functions.

## 4. Safety and security context (high level)
- **ISO 26262** (functional safety): a monitor that only reports is lower risk than one that acts; any automatic
  reaction (limp mode) would need hazard analysis and ASIL decomposition.
- **ISO/SAE 21434** (cybersecurity engineering): CAN-Guard fits as a detection control within TARA results; it
  complements prevention (AUTOSAR SecOC, gateways, firewalls), it does not replace it.
- **UNECE R155** requires a cybersecurity management system and monitoring capability for type approval; a research
  prototype does not satisfy it.
- Side-channel cross-checks (cf. HRL patent US 11394727) and ECU fingerprinting are complementary hardware ideas.
