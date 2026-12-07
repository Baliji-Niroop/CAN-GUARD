"""Attack injectors as FrameOps on the simulated frame plan (docs/design/05 §2-3, D-015).

SYNTHETIC ONLY: these functions manipulate rows of an in-memory frame plan produced by our own simulator, for the
python-can *virtual* bus or offline parquet files. They contain no real-vehicle identifiers and no transmission
code for physical interfaces (see docs/design/08).

A1: extra frames beside the genuine sender (stale counter and/or invalid CRC, doubled rate).
A2: genuine content replaced with valid counter/CRC/period (compromised sender or rewriting gateway).
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from canguard.can_layer.frames import FrameOp
from canguard.can_layer.messages import load_can_config


def _window(plan: pd.DataFrame, scen: dict) -> np.ndarray:
    t = plan["t_send"].to_numpy()
    return (t >= scen["start"]) & (t < scen["end"])


def _spoof_values(fam: str, prm: dict, genuine: np.ndarray, t: np.ndarray, start: float, end: float,
                  lookup) -> np.ndarray:
    if fam == "fixed_value":
        return np.full_like(genuine, prm["value"])
    if fam in ("constant_offset", "step"):
        return genuine + prm["offset"]
    if fam == "replay":
        return lookup(t - prm["lag_s"])
    raise ValueError(fam)


def value_attack_op(scen: dict, meas: pd.DataFrame, dt: float = 0.01) -> FrameOp:
    """fixed_value / constant_offset / step / replay at level A1 or A2 on one or more target signals."""
    fam, lvl, prm = scen["family"], scen["attacker_level"], scen["params"]
    targets = list(scen["targets"])
    msg_name = load_can_config().message_of_signal(targets[0]).name
    nmax = len(meas) - 1

    def op(msg, plan, rng):
        if msg.name != msg_name:
            return plan
        w = _window(plan, scen)
        if not w.any():
            return plan
        plan = plan.copy()
        t = plan["t_send"].to_numpy()[w]
        new_vals = {}
        for s in (x.name for x in msg.signals):
            col = meas[s].to_numpy()

            def lookup(tt, col=col):
                return col[np.clip((tt / dt).astype(int), 0, nmax)]

            if s in targets or fam == "replay":
                new_vals[s] = _spoof_values(fam, prm, plan.loc[w, s].to_numpy(), t, scen["start"], scen["end"],
                                            lookup)
        if lvl == "A2":
            for s, v in new_vals.items():
                plan.loc[w, s] = v
            return plan
        # A1: inject extra frames between the genuine ones
        inj = plan.loc[w].copy()
        for s, v in new_vals.items():
            inj[s] = v
        inj["t_send"] = inj["t_send"] + rng.uniform(0.2, 0.8, len(inj)) * msg.period_s
        inj["injected"] = True
        inj["keep"] = True
        bad = rng.random(len(inj)) < prm.get("bad_crc_prob", 0.7)
        inj["crc_override"] = np.where(bad, rng.integers(0, 256, len(inj)), -1)
        if fam == "replay":  # recorded frames carry their old counters
            inj["counter"] = ((inj["counter"].to_numpy() - int(round(prm["lag_s"] / msg.period_s))) % 16)
        else:  # attacker does not know the counter: random / stale
            inj["counter"] = rng.integers(0, 16, len(inj))
        return pd.concat([plan, inj], ignore_index=True)

    return op


def sample_attack_params(fam: str, level: str, targets: list[str], scen_cfg: dict, rng: np.random.Generator,
                         duration: float) -> dict:
    f = scen_cfg["attack"]["families"][fam]
    sgn = float(rng.choice([-1, 1]))
    prm: dict = {"bad_crc_prob": scen_cfg["attack"]["a1_bad_crc_prob"]} if level == "A1" else {}
    if fam == "fixed_value":
        lo, hi = scen_cfg["signals"][targets[0]]["fixed"]
        prm["value"] = 0.0 if rng.random() < f["exact_zero_prob"] else float(rng.uniform(lo, hi))
    elif fam in ("constant_offset", "step"):
        prm["offset"] = sgn * float(rng.uniform(*f["magnitude_x_scale"])) * scen_cfg["signals"][targets[0]]["scale"]
    elif fam == "replay":
        prm["lag_s"] = float(rng.uniform(f["min_lag_s"], max(f["min_lag_s"] + 1, duration)))
    return prm
