"""End-to-end inference: frames of one run -> verdicts (class, culprit, confidence, explanation). SIMULATED DATA."""

from __future__ import annotations

from functools import lru_cache

import joblib
import pandas as pd

from canguard.classify.explain import explain
from canguard.detect.analyze import Analysis, Calibration, analyze
from canguard.eval.runner import artifacts_dir


@lru_cache(maxsize=4)
def load_artifacts(profile: str = "quick"):
    d = artifacts_dir(profile)
    return Calibration.load(d / "calibration.json"), joblib.load(d / "models.joblib")


def verdicts(an: Analysis, models: dict, model: str = "random_forest") -> list[dict]:
    if not an.events:
        return []
    clf = models[model]
    X = pd.DataFrame(an.features)
    for c in clf.features:
        if c not in X:
            X[c] = 0.0
    P = clf.predict_proba(X)
    out = []
    for k, (e, s) in enumerate(zip(an.events, an.suspects, strict=True)):
        cls = str(P.iloc[k].idxmax())
        conf = float(P.iloc[k].max())
        out.append({
            "t_on": e.t_on, "t_off": e.t_off, "verdict": cls, "confidence": conf,
            "culprit": s.top, "suspect_set": s.suspect_set, "ranking": s.ranking[:5],
            "checks": e.checks, "messages": e.messages, "probabilities": P.iloc[k].to_dict(),
            "explanation": explain(s.top, cls, conf, an.features[k], s.suspect_set),
        })
    return out


def analyze_frames(frames: pd.DataFrame, duration: float, profile: str = "quick", model: str = "random_forest"):
    calib, models = load_artifacts(profile)
    an = analyze(frames, duration, calib)
    return an, verdicts(an, models, model)
