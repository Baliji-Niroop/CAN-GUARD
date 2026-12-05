"""CAN-Guard pipeline CLI (D-006).

python -m canguard.pipeline --profile quick|full data|train|eval|all

All outputs are derived from SIMULATED data.
"""

from __future__ import annotations

import argparse
import sys
import time


def step_data(profile: str, workers: int | None, store_frames: bool | None) -> None:
    from canguard.scenarios.labeler import data_dir, generate_dataset

    t0 = time.time()
    man = generate_dataset(profile, workers=workers, store_frames=store_frames)
    print(f"[data] {man['run_id'].nunique()} runs, {len(man)} manifest rows -> {data_dir(profile)} "
          f"({time.time() - t0:.0f} s)")
    print(man.groupby(["split", "class"]).size().unstack(fill_value=0).to_string())


def step_train(profile: str, workers: int | None) -> None:
    from canguard.eval.runner import train

    train(profile, workers=workers)


def step_eval(profile: str, workers: int | None) -> None:
    from canguard.eval.report import evaluate

    evaluate(profile, workers=workers)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="canguard.pipeline")
    ap.add_argument("--profile", default="quick", choices=["quick", "full"])
    ap.add_argument("--workers", type=int, default=None)
    ap.add_argument("--store-frames", action="store_true", default=None)
    ap.add_argument("steps", nargs="+", choices=["data", "train", "eval", "all"])
    a = ap.parse_args(argv)
    steps = ["data", "train", "eval"] if "all" in a.steps else a.steps
    for s in steps:
        if s == "data":
            step_data(a.profile, a.workers, a.store_frames)
        elif s == "train":
            step_train(a.profile, a.workers)
        elif s == "eval":
            step_eval(a.profile, a.workers)
    return 0


if __name__ == "__main__":
    sys.exit(main())
