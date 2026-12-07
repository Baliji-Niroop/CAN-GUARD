"""Event classifiers: a decision tree (explainable) and a random forest (used for inference), both
sigmoid-calibrated on validation events so the reported confidence is a probability."""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import pandas as pd
from sklearn.calibration import CalibratedClassifierCV
from sklearn.ensemble import RandomForestClassifier
from sklearn.frozen import FrozenEstimator
from sklearn.tree import DecisionTreeClassifier

CLASSES = ("normal", "fault", "attack", "benign_disturbance")


# Pinned feature set (tests/test_classify.py checks real event tables against it): a new numeric column in
# events.parquet must not silently become a model input.
FEATURE_COLUMNS = (
    "duration", "peak_z", "mean_abs_z", "onset_sharpness", "resid_noise_ratio", "spike_rate", "return_to_normal",
    "n_checks", "n_messages_timing",
    "chk_wheel_front_lr", "absmed_wheel_front_lr", "chk_wheel_rear_lr", "absmed_wheel_rear_lr",
    "chk_wheel_axle", "absmed_wheel_axle", "chk_engine_wheel", "absmed_engine_wheel",
    "chk_speed_accel", "absmed_speed_accel", "chk_steer_yaw", "absmed_steer_yaw",
    "chk_pedal_accel", "absmed_pedal_accel",
    "speed_mean", "accel_abs_mean", "steer_abs_mean", "brake_max", "throttle_mean",
    "counter_errors", "crc_errors", "dup_frames", "rate_ratio_max", "gap_max",
    "tmsg_WheelSpeeds", "tmsg_EngineData", "tmsg_Pedals", "tmsg_Steering", "tmsg_Dynamics",
    "culprit_score_top", "culprit_margin", "n_suspects", "suspect_group",
    "suspect_flatness", "flatness_delta", "diff_var_ratio", "exact_zero_frac", "at_limit_frac",
    "replay_similarity", "jitter_ratio",
)


def feature_columns(df: pd.DataFrame) -> list[str]:
    columns = [c for c in FEATURE_COLUMNS if c in df.columns]
    if not columns:
        raise ValueError("Event table has no supported feature columns")
    return columns


@dataclass
class EventClassifier:
    kind: str  # "decision_tree" | "random_forest"
    params: dict
    features: list[str] = field(default_factory=list)
    model: object = None
    calibrated: object = None

    def _X(self, df: pd.DataFrame) -> np.ndarray:
        return np.nan_to_num(df[self.features].to_numpy(dtype=float), nan=0.0, posinf=1e3, neginf=-1e3)

    def fit(self, train: pd.DataFrame, val: pd.DataFrame | None, seed: int = 0) -> EventClassifier:
        self.features = feature_columns(train)
        prm = dict(self.params)
        if self.kind == "decision_tree":
            self.model = DecisionTreeClassifier(random_state=seed, **prm)
        else:
            self.model = RandomForestClassifier(random_state=seed, **prm)
        self.model.fit(self._X(train), train["truth"].to_numpy())
        self.calibrated = None
        if val is not None and len(val) >= 20 and val["truth"].nunique() >= 2:
            # calibrate only on classes the model knows; drop unseen labels
            vv = val[val["truth"].isin(self.model.classes_)]
            if vv["truth"].nunique() >= 2:
                self.calibrated = CalibratedClassifierCV(FrozenEstimator(self.model), method="sigmoid")
                self.calibrated.fit(self._X(vv), vv["truth"].to_numpy())
        return self

    def predict_proba(self, df: pd.DataFrame) -> pd.DataFrame:
        est = self.calibrated if self.calibrated is not None else self.model
        P = est.predict_proba(self._X(df))
        out = pd.DataFrame(0.0, index=df.index, columns=list(CLASSES))
        for j, c in enumerate(est.classes_):
            out[c] = P[:, j]
        return out

    def predict(self, df: pd.DataFrame) -> tuple[np.ndarray, np.ndarray]:
        P = self.predict_proba(df)
        return P.idxmax(axis=1).to_numpy(), P.max(axis=1).to_numpy()
