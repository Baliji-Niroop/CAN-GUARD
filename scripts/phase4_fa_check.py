"""Phase 4 gate: calibrate on validation-normal runs, measure false alarms on a separate dev-holdout set.

Seeds: validation 20000+, dev-holdout 50000+ (NOT the test split; see DECISIONS D-024). SIMULATED DATA.
Writes docs/results/phase4_false_alarm_check.md.
"""

from __future__ import annotations

import argparse

from canguard.detect.detector import DetectorParams, calibrate_with_cv, cusum_stats, physics_alarms, segment
from canguard.physics.checks import compute_residuals
from canguard.physics.residuals import NoiseModel
from canguard.simulator.sim import simulate
from canguard.utils.config import REPO_ROOT, load_vehicle_config

CYC = ["city_stop_go", "arterial", "highway", "wltc_like"]


def main(n_per_cycle: int, duration: float, budget: float) -> str:
    p = load_vehicle_config().vehicle
    cycles = CYC * n_per_cycle
    val = [compute_residuals(simulate(c, 20000 + i, duration_s=duration).meas, p) for i, c in enumerate(cycles)]
    nm = NoiseModel.fit(val)
    prm = DetectorParams()
    S = [cusum_stats(r, nm, prm)[1] for r in val]
    th, margin = calibrate_with_cv(S, [duration] * len(S), prm, budget)
    prm.thresholds = th
    rows, n_ev = [], 0
    for i, c in enumerate(cycles):
        r = compute_residuals(simulate(c, 50000 + i, duration_s=duration).meas, p)
        _, s1 = cusum_stats(r, nm, prm)
        ev = segment(physics_alarms(s1, prm), r["t"].to_numpy(), prm)
        n_ev += len(ev)
        rows += [f"| {c} | {50000 + i} | {e.t_on:.1f} | {', '.join(e.checks)} |" for e in ev]
    hours = len(cycles) * duration / 3600
    rate = n_ev / hours
    lines = [
        "# Phase 4 false-alarm check (SIMULATED DATA)",
        "",
        f"Validation normal runs: {len(val)} x {duration:.0f} s ({hours:.2f} h), seeds 20000+.",
        f"Dev-holdout normal runs: {len(cycles)} x {duration:.0f} s ({hours:.2f} h), seeds 50000+.",
        f"Budget: {budget} event/h. CV-selected margin: {margin}.",
        "",
        "| check | threshold |",
        "|---|---|",
        *[f"| {k} | {v:.1f} |" for k, v in th.items()],
        "",
        f"**Dev-holdout false events: {n_ev} in {hours:.2f} h = {rate:.2f} /h "
        f"({'within' if rate <= budget else 'ABOVE'} budget).** Physics checks only (timing checks need frames).",
        "",
        "| cycle | seed | onset [s] | checks |",
        "|---|---|---|---|",
        *rows,
    ]
    out = REPO_ROOT / "docs" / "results" / "phase4_false_alarm_check.md"
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return f"{n_ev} events / {hours:.2f} h = {rate:.2f}/h, margin {margin}"


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--n-per-cycle", type=int, default=15)
    ap.add_argument("--duration", type=float, default=240.0)
    ap.add_argument("--budget", type=float, default=1.0)
    a = ap.parse_args()
    print(main(a.n_per_cycle, a.duration, a.budget))
