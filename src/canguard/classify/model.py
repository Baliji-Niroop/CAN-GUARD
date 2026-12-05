"""Event classifiers: decision tree (primary, explainable) and random forest (reference), sigmoid-calibrated on
validation events (docs/design/06 §7)."""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import pandas as pd
from sklearn.calibration import CalibratedClassifierCV
from sklearn.ensemble import RandomForestClassifier
from sklearn.frozen import FrozenEstimator
from sklearn.tree import DecisionTreeClassifier

CLASSES = ("normal", "fault", "attack", "benign_disturbance")
NON_FEATURES = {"run_id", "split", "event_idx", "t_on", "t_off", "checks", "messages", "suspects", "suspect_set",
                "top_suspect", "truth", "truth_family", "truth_targets", "truth_level", "scenario_idx", "kind",
                "cycle", "run_family"}


def feature_columns(df: pd.DataFrame) -> list[str]:
    return [c for c in df.columns if c not in NON_FEATURES and pd.api.types.is_numeric_dtype(df[c])]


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
