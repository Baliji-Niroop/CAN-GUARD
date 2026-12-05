"""Plot one simulated run per driving style into docs/results/ (Phase 2 deliverable). SIMULATED DATA."""

from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from canguard.simulator.cycles import generate_cycle  # noqa: E402
from canguard.simulator.sim import simulate  # noqa: E402
from canguard.utils.config import REPO_ROOT  # noqa: E402


def plot(cycle: str, seed: int, duration: float, out: Path) -> Path:
    cyc = generate_cycle(cycle, duration, seed)
    run = simulate(cyc, seed, duration_s=duration)
    m, tr = run.meas, run.truth
    fig, ax = plt.subplots(6, 1, figsize=(11, 13), sharex=True)
    ax[0].plot(m.t, cyc.v_target * 3.6, "k--", lw=1, label="target")
    for w in ("fl", "fr", "rl", "rr"):
        ax[0].plot(m.t, m[f"whl_spd_{w}"], lw=0.7, label=w.upper())
    ax[0].set_ylabel("wheel speed [km/h]")
    ax[0].legend(ncol=5, fontsize=8)
    ax[1].plot(m.t, m.eng_rpm, lw=0.7)
    ax[1].set_ylabel("engine [rpm]")
    a2 = ax[1].twinx()
    a2.step(m.t, m.gear, "r", lw=0.8, where="post")
    a2.plot(m.t, m.clutch_sw * 0.5, "g", lw=0.6)
    a2.set_ylabel("gear (red) / clutch (green)")
    ax[2].plot(m.t, m.throttle_pct, lw=0.7, label="throttle %")
    ax[2].plot(m.t, m.brake_press, lw=0.7, label="brake bar")
    ax[2].legend(fontsize=8)
    ax[3].plot(m.t, m.accel_x, lw=0.6, label="accel_x (IMU)")
    ax[3].plot(tr.t, tr.a, lw=0.6, label="true a")
    ax[3].set_ylabel("m/s²")
    ax[3].legend(fontsize=8)
    ax[4].plot(m.t, m.steer_angle, lw=0.7)
    ax[4].set_ylabel("steering wheel [deg]")
    ax[5].plot(m.t, m.yaw_rate, lw=0.7)
    ax[5].set_ylabel("yaw rate [deg/s]")
    ax[5].set_xlabel("time [s]")
    fig.suptitle(f"SIMULATED DATA — cycle={cycle} seed={seed}")
    fig.tight_layout()
    out.mkdir(parents=True, exist_ok=True)
    path = out / f"sim_{cycle}_seed{seed}.png"
    fig.savefig(path, dpi=90)
    plt.close(fig)
    return path


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--duration", type=float, default=240.0)
    args = ap.parse_args()
    for c in ("city_stop_go", "arterial", "highway", "wltc_like"):
        print(plot(c, args.seed, args.duration, REPO_ROOT / "docs" / "results"))
