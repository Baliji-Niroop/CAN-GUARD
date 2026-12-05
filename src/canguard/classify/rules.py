"""Hand-written rules baseline (docs/design/06 §7). Used by `physics_only` and as a sanity reference."""

from __future__ import annotations


def rules_class(f: dict) -> str:
    # 1. protocol anomalies are the strongest attack evidence
    if f.get("crc_errors", 0) > 0 or f.get("counter_errors", 0) > 0 or f.get("rate_ratio_max", 1) > 1.5:
        return "attack"
    # 2. exact replay of earlier data
    if f.get("replay_similarity", 0) > 0.9:
        return "attack"
    # 3. benign look-alikes: hard braking (ABS), wheel-axle only with strong throttle (spin), short accel spikes
    if f.get("brake_max", 0) > 60 and f.get("chk_wheel_axle", 0) > 0:
        return "benign_disturbance"
    if f.get("n_checks", 0) == 1 and f.get("chk_wheel_axle", 0) > 0 and f.get("throttle_mean", 0) > 25:
        return "benign_disturbance"
    if f.get("n_checks", 0) <= 2 and f.get("chk_speed_accel", 0) > 0 and f.get("duration", 99) < 1.5:
        return "benign_disturbance"
    if f.get("gap_max", 1) > 5 and f.get("duration", 0) < 0.5 and f.get("n_checks", 0) == 0:
        return "benign_disturbance"  # short natural frame-loss burst
    # 4. frozen values: stuck sensor unless a suspicious exact constant (0) on a single signal
    if f.get("suspect_flatness", 0) > 0.9:
        return "attack" if f.get("exact_zero_frac", 0) > 0.9 and f.get("onset_sharpness", 0) > 0.7 else "fault"
    # 5. noisy / spiky residuals look like hardware faults
    if f.get("diff_var_ratio", 0) > 0.7 or f.get("resid_noise_ratio", 0) > 4 or f.get("at_limit_frac", 0) > 0.5:
        return "fault"
    # 6. abrupt and clean -> attack
    if f.get("onset_sharpness", 0) > 0.7 and f.get("resid_noise_ratio", 99) < 2.5:
        return "attack"
    # 7. message silence without other evidence
    if f.get("gap_max", 1) > 5:
        return "attack" if f.get("duration", 0) > 1.0 else "fault"
    return "fault"
