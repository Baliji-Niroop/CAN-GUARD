"""Match detected events / windows to labelled scenarios (docs/design/07 §4)."""

from __future__ import annotations

import numpy as np

CLASS_MAP = {"fault": "fault", "attack": "attack", "benign": "benign_disturbance"}


def match_event(t_on: float, t_off: float, scenarios: list[dict], grace: float) -> int:
    """Index of the scenario with the largest overlap with [t_on, t_off] vs [start, end + grace]; -1 if none."""
    best, best_ov = -1, 0.0
    for k, s in enumerate(scenarios):
        ov = min(t_off, s["end"] + grace) - max(t_on, s["start"])
        if ov >= 0 and (best < 0 or ov > best_ov):
            best, best_ov = k, ov
    return best


def truth_of(idx: int, scenarios: list[dict]) -> str:
    return "normal" if idx < 0 else CLASS_MAP[scenarios[idx]["class"]]


def window_truth(t0: np.ndarray, t1: np.ndarray, scenarios: list[dict], min_frac: float = 0.5) -> np.ndarray:
    lab = np.array(["normal"] * len(t0), dtype=object)
    best = np.zeros(len(t0))
    for s in scenarios:
        ov = np.clip(np.minimum(t1, s["end"]) - np.maximum(t0, s["start"]), 0, None) / (t1 - t0)
        # short benign events (bumps, frame loss) count if they touch the window at all
        thr = 1e-9 if s["class"] == "benign" and s["end"] - s["start"] < 2.0 else min_frac
        hit = (ov >= thr) & (ov > best)
        lab[hit] = CLASS_MAP[s["class"]]
        best = np.where(hit, ov, best)
    return lab
