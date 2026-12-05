<!-- nav -->
[Docs index](../README.md) · [← 01_problem_statement](01_problem_statement.md) · [03_architecture →](03_architecture.md)

# 02 — Research analysis

Verification method: each related-work row was checked on 2026-12-05 by opening the source (or, where noted,
its search-engine/mirror metadata). Rows are marked **VERIFIED** only when title, venue and the claim used here
were confirmed. Nothing below is added from memory without that check.

## 1. Landscape of CAN security
- **No authentication.** Classical CAN (ISO 11898) frames carry an identifier, up to 8 data bytes and a CRC-15 for
  transmission errors only. Any node may transmit any identifier; receivers cannot tell who sent a frame.
- **Attack surfaces.** Physical OBD-II port (diagnostic dongles, insurance/fleet trackers), infotainment and
  telematics units with external radios (cellular, Wi-Fi, Bluetooth), compromised ECUs, and gateways bridging buses.
- **Common attack types.** *Injection* (extra frames with forged content), *spoofing* (forged content replacing
  genuine), *replay* (re-sending previously recorded frames), *flooding / DoS* (high-rate or high-priority frames
  starving the bus), *suspension* (silencing a sender so its message disappears).

## 2. Taxonomy of detection approaches

| Approach | Idea | Catches | Misses |
|---|---|---|---|
| Frequency / timing | Periodic messages have stable inter-arrival times | injection beside a live sender, flooding, suspension | content spoofing at the correct period (A2), replay at correct rate |
| Entropy-based | Bus- or ID-level entropy shifts under attack | flooding, large-scale injection | low-volume, targeted spoofing |
| Content / signal-based | Model the decoded signal values (ranges, rates, correlations) | out-of-range or implausible values | physically plausible fakes; needs DBC knowledge |
| ML on frames / windows | Classifier or anomaly model on raw bytes or decoded windows | patterns seen in training | unseen families, distribution shift; little explanation |
| ECU fingerprinting | Physical-layer (voltage, clock skew) identifies transmitter | masquerade from a different ECU | attacks from a compromised legitimate ECU; needs hardware access |
| Physics / plausibility | Signals must satisfy vehicle-dynamics relations | single/few-signal spoofs, many faults | attackers who keep all related signals consistent (stealth/A3) |
| Message authentication (AUTOSAR SecOC) | MAC + freshness value per PDU | forgery and replay by nodes without keys (prevention) | a compromised key-holding ECU; sensor faults (not its purpose); needs key management, bandwidth |

None of the detection-only approaches distinguishes *sensor fault* from *attack* by design; both are "anomalies".

## 3. Related work

| Work | Year / venue | Idea | What it catches | What it misses / stated limits | Relation to CAN-Guard | Status |
|---|---|---|---|---|---|---|
| SAID: State-aware Defense Against Injection Attacks on In-vehicle Network (Xue et al.) | 2022, USENIX Security | Check injected data against its semantics and the vehicle's dynamics/state | Message injection from connected devices (OBD dongles, diagnostic tools, T-Box) | No limitation stated on the page read | Closest prior idea: vehicle-state-aware injection defense. CAN-Guard re-implements the general idea openly and adds fault discrimination | VERIFIED |
| Intrusion Detection and Localization for Networked Embedded Control Systems (Lesi, Juliato et al.) | 2021, ESCAR USA; arXiv 2106.09826 | Physics-based IDS with state estimators, cross-loop context, adaptive thresholds | Attacks on control loops and their location; DC-motor testbed and simulated lane keeping | No limitation stated in abstract | Prior art for residual-based **localization**; CAN-Guard's signature matrix is a simple variant | VERIFIED (Intel affiliation inferred from overlapping inventors on US 11354406; not shown on arXiv page) |
| CASAD: CAN-Aware Stealthy-Attack Detection for In-Vehicle Networks (Nowdehi et al.) | 2019, arXiv preprint | Lightweight learned model of normal traffic, no vehicle-specific spec needed | Stealthy deviations in traffic; tested on a CAN prototype, a 2018 Volvo XC60 and public data from two vehicles | – | Real-vehicle evaluation CAN-Guard does not have | VERIFIED |
| Exploiting the Shape of CAN Data for In-Vehicle Intrusion Detection (Tyree et al., ORNL) | 2018, IEEE CAVS (VTC 2018); arXiv 1808.10840 | Distance from learned low-dimensional manifold + temporal jumps on it | Uncoordinated attacks; coordinated/replay attacks are design **targets** (single proof-of-concept experiment) | Coordinated attacks matching normal rate of change are missed | Data-driven counterpart to physics relations; same stealth limit as A3 | VERIFIED |
| CARdea: Two-Phase Plausibility-Based V2V Anomaly Detection (Pesé et al.) | 2026, VehicleSec (short paper) | Phase 1 in-vehicle plausibility on BSM kinematics; Phase 2 remote ML | Anomalous V2V messages incl. replay, Sybil, stealthy; 108 h simulated traffic | States Phase 1 may fail if kinematics are spoofed consistently — "an inherent limitation of physics-based detection" | Same honest limitation as our A3 analysis, different domain (V2V, not in-vehicle CAN) | VERIFIED |
| US 11354406 B2 — Physics-based approach for attack detection and localization in closed-loop controls for autonomous vehicles (Intel) | filed 2018, granted 2022 | Multiple state estimators → residuals | Detect, classify, localize attacks on control loops | – | Shows physics-based detection/localization is patented prior art; CAN-Guard claims no novelty here | VERIFIED |
| US 11394727 B2 — System and method for side-channel based detection of cyber-attack (HRL Laboratories) | filed 2018, granted 2022 | Compare bus-derived state sequence with side-channel (power, RF) state sequence | Attacks that make bus state disagree with physical side channels | Needs side-channel sensors | Hardware-side complement; future work only | VERIFIED |
| ORNL Multivariate Time Series Intermittent Fault Detection in CAN (Hespeler, Moriano et al.) | 2024, Zenodo 12807317 (CC BY 4.0) | Real CAN-derived time series @0.1 s with fault labels | Intermittent **faults** (power wire, spark-plug supply), stationary vehicle | Stationary vehicle; faults not attacks | Possible future sanity check of fault behaviour; not used in main results | VERIFIED |
| EngineAD: A Real-World Vehicle Engine Anomaly Detection Dataset (Hojjati et al.) | 2026, arXiv 2603.25955 | Expert-labelled telemetry, 25 vehicles, 6 months; 9 one-class models benchmarked | Early engine faults | Results vary across vehicles; simple models often match deep ones | Supports our preference for simple models; faults only | VERIFIED |
| HCRL Driving Dataset ("Ocslab"), Kwak, Woo, Kim — Know Your Master (PST 2016) | 2016 | ~23 h, 10 drivers, 51 decoded OBD-II features @1 Hz | Driver identification / anti-theft | Academic use only, no named license; decoded OBD-II values, not raw CAN | Possible sanity check of signal ranges | VERIFIED |
| A Review of OBD-II-Based ML Applications (Michailidis et al.) | 2025, Sensors 25(13):4057, DOI 10.3390/s25134057 | Review of ML on OBD-II data 2021–2025 across six domains | n/a (review) | Has a challenges/gaps section | Background on ML-on-OBD trends | VERIFIED (from search metadata and PMC listing PMC12251678; MDPI page not fetched directly) |
| commaai/opendbc | GitHub, MIT license | DBC files + CAN parse/pack code + car interfaces for openpilot | n/a | n/a | Reference for realistic signal naming/scaling; we do **not** copy any vehicle DBC | VERIFIED |
| AUTOSAR Specification of Secure Onboard Communication (SecOC, CP SWS) | AUTOSAR Classic Platform (e.g. R24-11) | Authenticator (truncated MAC) over data + freshness value | Forgery and replay by non-key-holders (prevention) | Compromised key holder; faults | Complementary prevention layer; CAN-Guard's counter/CRC is **not** SecOC and gives no cryptographic protection | VERIFIED (profile details not verified) |

## 4. Gap analysis
What remains under-served in the openly available work we checked:
1. **Explicit attack-vs-fault separation.** Detection papers above treat faults and attacks as one "anomaly" class or
   only one of them (ORNL, EngineAD = faults; SAID, CASAD = attacks).
2. **Benign look-alikes as first-class test cases** (tyre change, ABS, clutch slip) with a measured false-attack rate.
3. **Honest stealth-failure analysis.** CARdea and Tyree et al. *state* the consistent-attacker limit; we try to
   *quantify* it in-vehicle with a tiered attacker model.
4. **Accessible open implementation.** A reproducible simulator + CAN layer + labeled generator + evaluation that
   runs on a laptop on any OS.

**What is NOT novel:** physics/plausibility-based detection itself (SAID; Intel patent; Lesi et al.), residual-based
localization (Intel patent; Lesi et al.), timing-based IDS, the use of counters/CRC. CAN-Guard is an engineering and
evaluation contribution, on simulated data.

## 5. What I could not verify
- The Intel affiliation of Lesi et al. is inferred, not printed on the arXiv page.
- Sensors review details come from metadata, not the full text.
- Tyree et al. evaluate one proof-of-concept attack; claims about coordinated/replay coverage are design intent.
- AUTOSAR SecOC profile parameters (MAC/freshness lengths) were not checked in the primary specification.
- No real-vehicle data was used in this project; real-world noise levels and parameter values are assumptions.
