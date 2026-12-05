"""Template-based plain-language explanations (docs/design/06 §9)."""

from __future__ import annotations

PRETTY = {
    "whl_spd_fl": "Front-left wheel speed", "whl_spd_fr": "Front-right wheel speed",
    "whl_spd_rl": "Rear-left wheel speed", "whl_spd_rr": "Rear-right wheel speed", "eng_rpm": "Engine RPM",
    "gear": "Gear position", "throttle_pct": "Throttle position", "brake_press": "Brake pressure",
    "steer_angle": "Steering angle", "accel_x": "Longitudinal acceleration", "yaw_rate": "Yaw rate",
}
CLASS_TEXT = {"attack": "cyberattack", "fault": "sensor fault", "benign_disturbance": "benign driving effect",
              "normal": "no real problem (likely noise)"}


def family_guess(f: dict, cls: str) -> str:
    if f.get("crc_errors", 0) > 0 or f.get("counter_errors", 0) > 0:
        return "injected frames"
    if f.get("rate_ratio_max", 1) > 1.5:
        return "flooding"
    if f.get("gap_max", 1) > 5:
        return "missing frames" if cls != "attack" else "message suspension"
    if f.get("replay_similarity", 0) > 0.9:
        return "replay"
    if f.get("suspect_flatness", 0) > 0.9:
        return "stuck-at" if cls == "fault" else "fixed value"
    if f.get("at_limit_frac", 0) > 0.5 and f.get("exact_zero_frac", 0) < 0.5:  # resting 0 is not saturation
        return "saturation"
    if f.get("diff_var_ratio", 0) > 0.7 or f.get("resid_noise_ratio", 0) > 4:
        return "noise / spikes"
    if f.get("onset_sharpness", 0) < 0.3 and f.get("duration", 0) > 5:
        return "slow drift" if cls == "fault" else "ramp"
    return "offset / step"


def explain(signal: str | None, cls: str, conf: float, f: dict, suspect_set: list[str] | None = None) -> str:
    who = PRETTY.get(signal, signal or "Unknown signal")
    if suspect_set and len(suspect_set) > 1:
        who += " (or " + ", ".join(PRETTY.get(s, s) for s in suspect_set if s != signal) + ")"
    ev = []
    if f.get("suspect_flatness", 0) > 0.9:
        ev.append(f"value frozen for {f.get('duration', 0):.1f} s")
    if f.get("n_checks", 0):
        ev.append(f"{int(f['n_checks'])} physics check(s) disagree (peak {min(f.get('peak_z', 0), 999):.0f} sigma)")
    if f.get("replay_similarity", 0) > 0.9:
        ev.append("values repeat an earlier recording")
    proto = f.get("crc_errors", 0) + f.get("counter_errors", 0) > 0 or f.get("rate_ratio_max", 1) > 1.5 \
        or f.get("gap_max", 1) > 5
    ev.append("counters and timing anomalous" if proto else "counters and timing normal")
    fam = family_guess(f, cls)
    return f"{who} looks like a {CLASS_TEXT.get(cls, cls)} ({fam}): " + "; ".join(ev) + f"; confidence {conf:.2f}."
