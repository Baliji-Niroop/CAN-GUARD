"""Cached data access for the dashboard (artifacts, run index, analyses, result tables)."""

from __future__ import annotations

import json
from dataclasses import dataclass

import numpy as np
import pandas as pd
import streamlit as st

from canguard.eval.runner import artifacts_dir, frames_for
from canguard.scenarios.labeler import build_run, data_dir, load_spec
from canguard.utils.config import REPO_ROOT

RESULTS = REPO_ROOT / "docs" / "results"


def available_profiles() -> list[str]:
    return [p for p in ("full", "quick") if (artifacts_dir(p) / "models.joblib").exists()
            and (data_dir(p) / "runs").exists()]


def current_profile() -> str | None:
    profiles = available_profiles()
    if not profiles:
        return None
    p = st.session_state.get("profile")
    return p if p in profiles else profiles[0]


@st.cache_resource(show_spinner="Loading the trained detector and classifier…")
def artifacts(profile: str):
    from canguard.infer import load_artifacts

    return load_artifacts(profile)


@st.cache_data(show_spinner="Indexing recorded drives…")
def run_index(profile: str) -> pd.DataFrame:
    rows = []
    for p in sorted((data_dir(profile) / "runs").iterdir()):
        lab = json.loads((p / "labels.json").read_text(encoding="utf-8"))
        sc = lab["scenarios"]
        main = next((s for s in sc if s["class"] in ("attack", "fault")), sc[0] if sc else None)
        rows.append({
            "run_id": lab["run_id"], "split": lab["split"], "cycle": lab["cycle"], "duration_s": lab["duration_s"],
            "what": "normal" if not sc else main["class"], "family": "" if not sc else main["family"],
            "level": (main or {}).get("attacker_level") or "", "targets": ", ".join((main or {}).get("targets", [])[:3]),
            "n_scenarios": len(sc),
        })
    return pd.DataFrame(rows)


@dataclass
class Result:
    grid: pd.DataFrame
    z: np.ndarray
    verdicts: list[dict]
    features: list[dict]
    labels: dict | None
    duration: float


def analyse_frames(profile: str, frames: pd.DataFrame, duration: float, labels: dict | None) -> Result:
    from canguard.detect.analyze import analyze
    from canguard.infer import verdicts

    calib, models = artifacts(profile)
    an = analyze(frames, duration, calib)
    return Result(an.grid, an.z, verdicts(an, models), an.features, labels, duration)


@st.cache_data(show_spinner="Re-playing the drive through CAN-Guard…", max_entries=32)
def analyse_saved(profile: str, run_id: str) -> Result:
    spec = load_spec(profile, run_id)
    frames, labels = frames_for(spec, profile)
    return analyse_frames(profile, frames, spec["duration_s"], labels)


@st.cache_data(show_spinner="Simulating the drive and analysing it…", max_entries=32)
def analyse_spec(profile: str, spec_json: str) -> Result:
    spec = json.loads(spec_json)
    br = build_run(spec)
    return analyse_frames(profile, br.frames, spec["duration_s"], br.labels)


@st.cache_data(show_spinner=False)
def result_table(name: str) -> pd.DataFrame | None:
    f = RESULTS / f"{name}.csv"
    return pd.read_csv(f, index_col=0) if f.exists() else None
