# 06 — Detection and classification design

Pipeline: decoded 100 Hz signals + timing metadata → residuals → z-normalisation → EWMA/CUSUM alarms →
event segmentation → culprit ranking → event features → classifier → explanation.

## 1. Physics checks
Notation: wheel speeds v_FL..v_RR in m/s (decoded km/h ÷ 3.6), v_ref = (v_RL + v_RR)/2 (rear axle, non-driven),
v_d = (v_FL + v_FR)/2 (driven axle), ψ̇ in rad/s, δ = steer_angle/i_s in rad. LP = 2nd-order Butterworth 2 Hz
(causal, `scipy.signal.lfilter`) applied identically to both sides of each comparison.

| Check id | Residual r(t) | Unit | Masked when | Signals involved (sign of ∂r/∂signal) |
|---|---|---|---|---|
| `wheel_front_lr` | (v_FR − v_FL) − ψ̇·t_f | m/s | v_ref < 1 m/s | FL −, FR +, yaw − |
| `wheel_rear_lr` | (v_RR − v_RL) − ψ̇·t_r | m/s | v_ref < 1 m/s | RL −, RR +, yaw − |
| `wheel_axle` | v_d − √(v_ref² + (Lψ̇)²) | m/s | v_ref < 1 m/s | FL +, FR +, RL −, RR − |
| `engine_wheel` | (n − n_pred(v_d, gear)) / max(n_pred, 1000) | – (relative) | gear = 0, clutch = 1, ≤0.8 s after either, launch zone gear ≤ 1 & v_d < 4.5 m/s (D-019) | rpm +, FL −, FR −, gear ± |
| `speed_accel` | LP(a_x) − LP(dv_ref/dt) | m/s² | never | accel +, RL −, RR − |
| `steer_yaw` | LP(ψ̇) − LP(lag_τψ(ψ̇_ss(δ, v_ref))) | rad/s | v_ref < 2 m/s | yaw +, steer − |
| `pedal_accel` | LP(a_x) − LP(a_pred(throttle, brake, gear, rpm, v_ref)) | m/s² | clutch = 1, gear = 0 | accel +, throttle −, brake +, gear ± |

`a_pred` uses the nominal force model of `04` §3.2 with nominal mass. It is deliberately the weakest check (payload
and grade change it); its noise σ is estimated accordingly.

A seventh "check family" is **timing**, computed per message, not per signal (§4).

## 2. Normalisation
For each check j, σ_j is a robust scale (1.4826 × MAD) of r_j on **validation normal runs only**, after masking,
computed in three speed bins (<20, 20–60, >60 km/h) to absorb speed-dependent noise. z_j(t) = r_j(t)/σ_j(bin(t)).
Stored in `artifacts/<profile>/calibration.json`.

## 3. Culprit localization (signature matrix)
Signature matrix Σ ∈ {−1, 0, +1}^{|S|×|C|} from the sign column of the table above (ambiguous-sign entries such as
`gear` are encoded as 0 in the cosine score but listed as "participates").

For an event, the observed pattern p_j = median over the event of z_j(t), using only checks unmasked for ≥50 % of
the event. Score per signal i:

  score_i = |cos(p, Σ_i)| · (1 − penalty_i),  penalty_i = fraction of Σ_i's checks that are quiet (|p_j| < 2).

Absolute cosine is used because the spoof/fault direction is unknown, while the *relative* signs between checks still
separate e.g. FL from FR. Output: ranking; **suspect set** = all signals with score ≥ score_top − 0.05. Known
structural ambiguities with the available checks (documented, not hidden): {`throttle_pct`, `brake_press`} share
only `pedal_accel`; `steer_angle` vs `yaw_rate` are separable only because yaw also enters the wheel checks.
If timing anomalies dominate an event (§4), the suspects are the signals of the anomalous message(s).

## 4. Timing / counter / CRC checks
Per message and per 100 ms bin: frame count ratio (observed / expected), counter errors (Δcounter mod 16 ∉ {1,2,3} —
small forward skips are natural loss), CRC failures, duplicate payloads within one period, and silence
(no frame for > 5 periods). Timing z-scores use validation-normal statistics of the frame-count ratio.

## 5. Detection
- EWMA on z_j with λ = 0.1 (≈ 0.1 s memory at 100 Hz) to suppress single-sample noise.
- Two-sided CUSUM on the EWMA output: S⁺ = max(0, S⁺ + z̃ − k), S⁻ = max(0, S⁻ − z̃ − k), k = 1.0;
  alarm when max(S⁺, S⁻) > h_j.
- h_j is calibrated by bisection on validation normal runs so that the **merged** event rate is ≤ the false-alarm
  budget (`07`): 1 false event per hour of normal driving.
- Timing alarm: any CRC failure, any counter error, silence, or frame-count ratio > 1.5 sustained 200 ms.
- **Segmentation:** union of all alarms; gaps < 1.0 s merged; an event closes after 1.0 s without alarms; events
  < 0.1 s dropped. Each event records onset, end, involved checks and messages.

## 6. Event features (all explainable)
| Feature | Meaning |
|---|---|
| `onset_sharpness` | max |Δz| over 0.2 s at onset / peak |z| (abrupt spoofs ≈ 1) |
| `duration` | s |
| `peak_z`, `mean_abs_z` | magnitude |
| `resid_noise_ratio` | std of high-passed residual in event / normal σ (noisy faults ≫ 1) |
| `suspect_flatness` | fraction of exactly repeated consecutive values of the top suspect (stuck-at, fixed spoof) |
| `suspect_quant_irregularity` | variance of first difference relative to normal (clean spoofs low, noise faults high) |
| `n_checks`, `n_signals` | checks in alarm; suspects in set |
| `speed_mean`, `accel_abs_mean`, `steer_abs_mean`, `brake_max` | driving-state context |
| `jitter_std_ratio` | inter-arrival jitter / nominal |
| `counter_errors`, `crc_errors`, `rate_ratio_max`, `silence_max` | protocol anomalies |
| `replay_similarity` | max normalised cross-correlation of the suspect signal in the event vs earlier windows of the run |
| `return_to_normal` | residual after the event vs before (clean return ≈ 1) |
| `spike_rate` | z sign changes / s of the top suspect's checks |
| `culprit_score_top`, `culprit_margin` | localisation confidence |

## 7. Classifiers
Output classes: `normal`, `fault`, `attack`, `benign_disturbance`.
- **Rules baseline** (documented in `classify/rules.py`): protocol anomaly → attack; high `replay_similarity`
  → attack; flatness ≥ 0.9 with clean timing → fault unless value is exactly 0 or a round number on a single
  signal (ambiguous → attack); `resid_noise_ratio` > 4 or spikes → fault; involvement of wheel axle/engine checks
  with high braking or throttle → benign; sharp onset (≥ 0.7) and clean residual → attack; else fault.
- **Decision tree** (max_depth 6, class_weight balanced) — primary explainable model.
- **Random forest** (300 trees, min_samples_leaf 3, balanced) — stronger reference.
- Probabilities calibrated with `CalibratedClassifierCV(method="sigmoid")` fitted on validation events; reported
  confidence = max class probability.

## 8. Baselines for the ablation
| Id | Name | Input | Detector / classifier |
|---|---|---|---|
| (a) | `timing_only` | timing/counter/CRC stats | timing alarms + rules (protocol anomaly → attack, silence/loss → fault) |
| (b) | `ml_only` | raw decoded signals in 2 s windows (mean, std, min, max, Δ, last−first, flatness per signal), **no residuals** | random forest window classifier (4 classes); events = merged non-normal windows |
| (c) | `physics_only` | residual detector | fixed thresholds + rules baseline |
| (d) | `canguard` | residual detector + timing + event features | calibrated random forest / decision tree |

## 9. Explanation generator
Template: "{Signal pretty name} looks like a **{class} ({family guess})**: {evidence 1}; {evidence 2};
counters and timing {normal|anomalous}; confidence {c:.2f}." Family guess comes from the dominant feature
(e.g. flatness → stuck-at / fixed value; ramp shape → drift / ramp; replay similarity → replay).
