"""Turn an event (verdict + features + suspects) into a structured plain-language interpretation.

Every statement is derived from a measured feature value; thresholds mirror the documented rules
(src/canguard/classify/rules.py, explain.py). The verdict itself comes from the trained classifier.
"""

from __future__ import annotations

from ui.content import CHECKS_INFO, SIGNALS_INFO, TRUTH_LABEL, VERDICTS


def signal_name(s: str | None) -> str:
    return SIGNALS_INFO.get(s, (s or "unknown signal", ""))[0]


def confidence_text(c: float) -> str:
    if c >= 0.8:
        return f"High ({c:.0%}): the classifier is fairly sure."
    if c >= 0.55:
        return f"Medium ({c:.0%}): likely, but treat with some caution."
    return f"Low ({c:.0%}): uncertain — the evidence fits more than one explanation."


def evidence(v: dict, f: dict) -> list[tuple[str, str]]:
    """(finding, what it means) pairs, strongest first."""
    out: list[tuple[str, str]] = []
    if v["checks"]:
        names = ", ".join(CHECKS_INFO[c][0] for c in v["checks"])
        peak = min(f.get("peak_z", 0), 999)
        out.append((f"{len(v['checks'])} physics check(s) disagree: {names}. Peak deviation {peak:.0f}σ.",
                    "These relations must hold for a real car; normal noise stays below about 3σ."))
    cnt, crc = f.get("counter_errors", 0), f.get("crc_errors", 0)
    if cnt or crc:
        out.append((f"{int(cnt)} counter errors and {int(crc)} checksum (CRC) errors in this window.",
                    "A second sender is putting frames on the bus — strong evidence of injection."))
    if f.get("rate_ratio_max", 1) > 1.5:
        out.append((f"Message rate up to {f['rate_ratio_max']:.1f}× its normal rate.",
                    "Extra frames are being injected (flooding or injection beside the real sender)."))
    if f.get("gap_max", 1) > 5:
        out.append((f"A message went silent for {f['gap_max']:.0f} periods.",
                    "Either a deliberate suspension or a lost sensor/ECU; longer silences point to suspension."))
    if f.get("replay_similarity", 0) > 0.9:
        out.append((f"The values repeat an earlier part of the drive (similarity {f['replay_similarity']:.2f}).",
                    "Real sensors never reproduce their own noise exactly — this looks like a replay."))
    if f.get("suspect_flatness", 0) > 0.9:
        out.append((f"{signal_name(v['culprit'])} is frozen ({f['suspect_flatness']:.0%} of samples identical).",
                    "Typical of a stuck sensor — or of an attacker pinning a fixed value."))
    if f.get("exact_zero_frac", 0) > 0.5 and v["culprit"] and not v["culprit"].startswith(("throttle", "brake")):
        out.append((f"{signal_name(v['culprit'])} reads exactly 0 for {f['exact_zero_frac']:.0%} of the event.",
                    "Either a dropped-out sensor or a spoofed 'zero'."))
    dvr = f.get("diff_var_ratio", 0)
    if dvr > 0.7:
        out.append((f"{signal_name(v['culprit'])} became about {10**dvr:.0f}× noisier than just before.",
                    "Broken wiring and failing sensors are noisy; spoofed values are usually clean."))
    elif dvr < -0.7:
        out.append((f"{signal_name(v['culprit'])} became much smoother than just before.",
                    "Suspiciously clean values are typical of synthetic (spoofed) data or a frozen sensor."))
    s = f.get("onset_sharpness", 0)
    if v["checks"]:
        if s > 0.7:
            out.append(("The disagreement appeared abruptly (within ~0.2 s).", "Attacks tend to start abruptly."))
        elif s < 0.3 and f.get("duration", 0) > 5:
            out.append(("The disagreement grew slowly.", "Slow growth looks like drift — or a careful ramp attack."))
    if f.get("brake_max", 0) > 60:
        out.append((f"Very hard braking at the same time (brake pressure up to {f['brake_max']:.0f} bar).",
                    "ABS braking makes wheel speeds dip — a normal effect."))
    if not (cnt or crc or f.get("rate_ratio_max", 1) > 1.5 or f.get("gap_max", 1) > 5):
        out.append(("Counters, checksums and timing are normal.",
                    "The sender looks legitimate — the problem, if any, is in the value itself."))
    return out


def culprit_text(v: dict) -> str:
    if not v["culprit"]:
        return "No single signal stands out."
    rk = v["ranking"]
    if rk[0][1] < 0.3:
        return (f"No signal's fingerprint matches the observed pattern well (best: {signal_name(v['culprit'])}, "
                f"{rk[0][1]:.2f} on a 0–1 scale), so the culprit is **uncertain**. This happens when only timing "
                "rules fired or the pattern is unusual.")
    txt = (f"**{signal_name(v['culprit'])}** best explains which checks fired (fingerprint match "
           f"{rk[0][1]:.2f} on a 0–1 scale).")
    others = [s for s in v["suspect_set"] if s != v["culprit"]]
    if others:
        txt += (" The physics cannot fully separate it from " + ", ".join(signal_name(s) for s in others)
                + " — treat these as joint suspects.")
    elif len(rk) > 1:
        txt += f" Next best: {signal_name(rk[1][0])} ({rk[1][1]:.2f})."
    return txt


def truth_for(v: dict, labels: dict | None, grace: float = 2.0) -> dict | None:
    """The labelled scenario overlapping this event, if any (simulator ground truth)."""
    if not labels:
        return None
    best, ov_best = None, -1.0
    for s in labels["scenarios"]:
        ov = min(v["t_off"], s["end"] + grace) - max(v["t_on"], s["start"])
        if ov > 0 and ov > ov_best:
            best, ov_best = s, ov
    return best


def truth_check(v: dict, labels: dict | None) -> tuple[str, bool | None]:
    if labels is None:
        return ("No ground truth for this drive.", None)
    s = truth_for(v, labels)
    if s is None:
        ok = v["verdict"] in ("normal", "benign_disturbance")
        return ("Nothing was injected at this time (it is a false alarm"
                + (", but it was correctly rated harmless)." if ok else ")."), ok)
    truth = TRUTH_LABEL[s["class"]]
    ok = truth == v["verdict"]
    tg = ", ".join(signal_name(t) for t in s["targets"][:3])
    on = f" — on {tg}" if tg else ""
    lvl = f" (attacker level {s['attacker_level']})" if s.get("attacker_level") else ""
    return (f"Simulator injected **{s['family'].replace('_', ' ')}**{lvl} — class: "
            f"{VERDICTS[truth]['label'].lower()}{on} — from {s['start']:.1f} s to {s['end']:.1f} s.", ok)
