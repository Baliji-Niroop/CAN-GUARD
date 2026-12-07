"""Match detected events / windows to labelled scenarios (docs/design/07 §4)."""

from __future__ import annotations

CLASS_MAP = {"fault": "fault", "attack": "attack", "benign": "benign_disturbance"}


def match_event(t_on: float, t_off: float, scenarios: list[dict], grace: float) -> int:
    """Index of the scenario with the largest overlap with [t_on, t_off] vs [start, end + grace]; -1 if none."""
    best, best_ov = -1, 0.0
    for k, s in enumerate(scenarios):
        ov = min(t_off, s["end"] + grace) - max(t_on, s["start"])
        if ov > 0 and (best < 0 or ov > best_ov):
            best, best_ov = k, ov
    return best


def truth_of(idx: int, scenarios: list[dict]) -> str:
    return "normal" if idx < 0 else CLASS_MAP[scenarios[idx]["class"]]
