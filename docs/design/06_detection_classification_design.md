<!-- nav -->
[Docs index](../README.md) · [← 05_threat_and_fault_model](05_threat_and_fault_model.md) · [07_evaluation_plan →](07_evaluation_plan.md)

# 06 — Detection and classification design

Pipeline: decoded 100 Hz signals + timing metadata → residuals → z-normalisation → EWMA/CUSUM alarms →
event segmentation → culprit ranking → event features → classifier → explanation.

## 1. Physics checks
Masking uses v_mask = max of the four wheel speeds, so spoofing some wheels to zero cannot switch checks off
(D-022). Notation: wheel speeds v_FL..v_RR in m/s (decoded km/h ÷ 3.6), v_ref = (v_RL + v_RR)/2 (rear axle, non-driven),
v_d = (v_FL + v_FR)/2 (driven axle), ψ̇ in rad/s, δ = steer_angle/i_s in rad. LP = 2nd-order Butterworth 2 Hz
(causal, `scipy.signal.lfilter`) applied identically to both sides of each comparison.

| Check id | Residual r(t) | Unit | Masked when | Signals involved (sign of ∂r/∂signal) |
|---|---|---|---|---|
| `wheel_front_lr` | (v_FR − v_FL) − (exact rigid-body front difference) | m/s | v_mask < 1 m/s | FL −, FR +, yaw − |
| `wheel_rear_lr` | (v_RR − v_RL) − ψ̇·t_r | m/s | v_mask < 1 m/s | RL −, RR +, yaw − |
| `wheel_axle` | v_d − √((v_ref/(1+s_r))² + (Lψ̇)²)·(1+s_f), s_f/s_r = nominal tyre slip from m·LP(a_x)+F_res (D-023) | m/s | v_mask < 1 m/s | FL +, FR +, RL −, RR −, accel − |
| `engine_wheel` | (n − n_pred(v_d, gear)) / max(n_pred, 1000) | – (relative) | gear = 0, clutch = 1, ≤0.8 s after either, launch zone gear ≤ 1 & v_d < 4.5 m/s (D-019) | rpm +, FL −, FR −, gear ± |
| `speed_accel` | LP(a_x) − d/dt LP(v_ref) | m/s² | v_mask < 1 m/s within the last 1 s | accel +, RL −, RR − |
| `steer_yaw` | LP(ψ̇) − LP(lag_τψ(ψ̇_ss(δ, v_ref))) | rad/s | v_mask < 2 m/s | yaw +, steer − |
| `pedal_accel` | LP(a_x) − LP(a_pred(throttle, brake, gear, rpm, v_ref)) | m/s² | v_mask < 1, clutch/neutral/launch zone (+0.8 s) | accel +, throttle −, brake +, gear ± |

`a_pred` uses the nominal force model of `04` §3.2 with nominal mass. It is deliberately the weakest check (payload
and grade change it); its noise σ is estimated accordingly.

A seventh "check family" is **timing**, computed per message, not per signal (§4).

## 2. Normalisation
For each check j, σ_j is a robust scale (1.4826 × MAD) of r_j on **validation normal runs only**, after masking,
computed in three speed bins (<20, 20–60, >60 km/h) to absorb speed-dependent noise. z_j(t) = r_j(t)/σ_j(bin(t)).
Stored in `artifacts/<profile>/calibration.json`.

## 3. Culprit localization (signature matrix + Jacobian)
The qualitative signature Σ ∈ {−1, 0, +1, p}^{|S|×|C|} (sign column of the table above; `p` = participates with
context-dependent sign) documents which checks see which signal. For scoring, CAN-Guard uses a **context-dependent
Jacobian** J (D-025): finite differences of the static (steady-state) check equations at the event's operating point
(median decoded values in the 2 s before onset), divided by the calibrated σ of that speed bin, so J_ij is "z-units
per unit error on signal i". For the event pattern p_j = median z_j (and q_j = RMS z_j for noisy faults whose median
is ≈ 0), using only checks available for ≥ 50 % of the event:

  score_i = max(|cos(p, J_i)|, 0.95·cos(q, |J_i|))

i.e. least-squares fit of "a constant error on signal i". Ties within the margin are ordered by the signed fit and
then by the signal's own activity change (|log₁₀| ratio of first-difference variance in the event vs the 10 s before),
which separates e.g. a noisy FL sensor from FR when the RMS pattern alone is symmetric (D-033). Signals with no non-zero available J entries fall back to
a participation score. **Suspect set** = all signals with score ≥ score_top − 0.05. Known structural ambiguities
(not hidden): {`throttle_pct`, `brake_press`} only enter `pedal_accel`; `steer_angle` vs `yaw_rate` separate only when
the yaw error is large enough to move the wheel checks; `speed_accel` sees constant wheel offsets only at onset.
If timing anomalies dominate an event (§4), the suspects are the signals of the anomalous message(s).

## 4. Timing / counter / CRC checks
Per message and per 100 ms bin: frame count ratio (observed / expected), counter errors (Δcounter mod 16 ∉ {1,2,3} —
small forward skips are natural loss), CRC failures, duplicate payloads within one period, and silence
(no frame for > 5 periods). Timing z-scores use validation-normal statistics of the frame-count ratio.

## 5. Detection
- Per check and sample: deviation d = r − centre(speed bin); a tracked bias b is subtracted: x = (d − b)/σ(bin).
  During the first 20 s **of the run** (time-based) b adapts fast (τ = 5 s) and no alarm is raised (learns per-run
  sensor offsets). Afterwards b adapts slowly (τ = 120 s) and **only while the check is quiet** (|x| < 2), so a fault
  or attack is not learned as "bias" (D-032). Scenario injections start ≥ 25 s into a run.
- EWMA on x with λ = 0.1; two-sided CUSUM on the EWMA output: S⁺ = max(0, S⁺ + x̃ − k), S⁻ = max(0, S⁻ − x̃ − k),
  k = 1.0; alarm when max(S⁺, S⁻) > h_j. Masked samples reset the statistics.
- h_j calibration on validation normal runs: per check the smallest h giving ≤ budget/7 events/h, times a safety
  margin; then a common scale-up until the merged rate meets the budget. The margin is chosen by **2-fold
  cross-validation inside the validation set** (smallest margin in {1.0 … 5.0} whose pooled held-out false events meet
  the budget, D-035) — never by looking at test data.
- Timing alarm: any CRC failure, any counter error, silence > 5 periods, or frame-count ratio > 1.5 for 200 ms.
- **Segmentation:** union of all alarms; gaps < 1.0 s merged; events < 0.1 s dropped. Each event records onset,
  end, involved checks and messages.

## 6. Event features (all explainable)
| Feature | Meaning |
|---|---|
| `onset_sharpness` | max |Δz| over 0.2 s at onset / peak |z| (abrupt spoofs ≈ 1) |
| `duration` | s |
| `peak_z`, `mean_abs_z` | magnitude |
| `resid_noise_ratio` | std of high-passed residual in event / normal σ (noisy faults ≫ 1) |
| `suspect_flatness` | fraction of exactly repeated consecutive values of the top suspect (stuck-at, fixed spoof) |
| `diff_var_ratio`, `flatness_delta`, `exact_zero_frac`, `at_limit_frac` | log₁₀ variance ratio of first differences vs the 10 s before (clean spoofs low, noise faults high); change in flatness; share of exact zeros; share at the physical sensor range limits |
| `n_checks`, `n_messages_timing` | checks / messages in alarm |
| `speed_mean`, `accel_abs_mean`, `steer_abs_mean`, `brake_max`, `throttle_mean` | driving-state context |
| `jitter_ratio` | inter-arrival jitter of the suspect's message / nominal |
| `counter_errors`, `crc_errors`, `dup_frames`, `rate_ratio_max`, `gap_max`, `tmsg_<message>` | protocol anomalies |
| `replay_similarity` | max normalised cross-correlation of the suspect signal in the event vs earlier windows of the run |
| `return_to_normal` | residual after the event vs before (clean return ≈ 1) |
| `spike_rate` | z sign changes / s of the top suspect's checks |
| `culprit_score_top`, `culprit_margin`, `n_suspects`, `suspect_group` | localisation confidence |
| `chk_<check>`, `absmed_<check>` | which checks alarmed; |median z| per check |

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
