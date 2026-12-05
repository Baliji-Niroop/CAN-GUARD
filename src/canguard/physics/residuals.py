"""Noise model for residual normalisation, fitted on VALIDATION NORMAL runs only (docs/design/06 §2)."""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from canguard.physics.checks import CHECKS

SPEED_BINS_MPS = (0.0, 20 / 3.6, 60 / 3.6, np.inf)
SIGMA_FLOOR = {
    "wheel_front_lr": 0.01, "wheel_rear_lr": 0.01, "wheel_axle": 0.01, "engine_wheel": 0.002,
    "speed_accel": 0.01, "steer_yaw": 0.0003, "pedal_accel": 0.005,
}


def speed_bin(v_mask: np.ndarray) -> np.ndarray:
    return np.clip(np.digitize(np.nan_to_num(v_mask), SPEED_BINS_MPS[1:-1]), 0, len(SPEED_BINS_MPS) - 2)


@dataclass
class NoiseModel:
    center: dict[str, list[float]] = field(default_factory=dict)
    sigma: dict[str, list[float]] = field(default_factory=dict)

    @classmethod
    def fit(cls, residuals: list[pd.DataFrame]) -> NoiseModel:
        R = pd.concat(residuals, ignore_index=True)
        b = speed_bin(R["v_mask"].to_numpy())
        nm = cls()
        for c in CHECKS:
            x = R[c].to_numpy()
            cen, sig = [], []
            for k in range(len(SPEED_BINS_MPS) - 1):
                xs = x[(b == k) & ~np.isnan(x)]
                if xs.size < 200:
                    xs = x[~np.isnan(x)]
                med = float(np.median(xs)) if xs.size else 0.0
                mad = float(1.4826 * np.median(np.abs(xs - med))) if xs.size else 1.0
                cen.append(med)
                sig.append(max(mad, SIGMA_FLOOR[c]))
            nm.center[c], nm.sigma[c] = cen, sig
        return nm

    def arrays(self, res: pd.DataFrame) -> tuple[np.ndarray, np.ndarray]:
        """Per-sample (center, sigma) matrices of shape (n, n_checks)."""
        b = speed_bin(res["v_mask"].to_numpy())
        cen = np.column_stack([np.asarray(self.center[c])[b] for c in CHECKS])
        sig = np.column_stack([np.asarray(self.sigma[c])[b] for c in CHECKS])
        return cen, sig

    def to_dict(self) -> dict:
        return {"center": self.center, "sigma": self.sigma, "speed_bins_mps": [float(x) for x in SPEED_BINS_MPS[:-1]]}

    @classmethod
    def from_dict(cls, d: dict) -> NoiseModel:
        return cls(center=d["center"], sigma=d["sigma"])
