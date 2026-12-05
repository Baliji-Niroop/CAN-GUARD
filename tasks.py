"""Cross-platform task runner (Windows-friendly alternative to the Makefile).

Usage:  python tasks.py <task> [<task> ...]
Tasks mirror the Makefile targets: setup lint test quick data train eval dashboard all audit.
"""

from __future__ import annotations

import subprocess
import sys

PY = sys.executable


def run(*args: str) -> None:
    print("+", " ".join(args), flush=True)
    r = subprocess.run(args)
    if r.returncode != 0:
        sys.exit(r.returncode)


def setup() -> None:
    """Pinned install on the reference interpreter (3.15); falls back to pyproject ranges elsewhere."""
    if sys.version_info[:2] == (3, 15):
        r = subprocess.run([PY, "-m", "pip", "install", "-r", "requirements-lock.txt"])
        if r.returncode == 0:
            run(PY, "-m", "pip", "install", "-e", ".", "--no-deps")
            return
    run(PY, "-m", "pip", "install", "-e", ".[dev]")


def lint() -> None:
    run(PY, "-m", "ruff", "check", "src", "tests", "app", "scripts", "tasks.py")


def test() -> None:
    run(PY, "-m", "pytest")


def quick() -> None:
    run(PY, "-m", "canguard.pipeline", "--profile", "quick", "all")


def data() -> None:
    run(PY, "-m", "canguard.pipeline", "--profile", "full", "data")


def train() -> None:
    run(PY, "-m", "canguard.pipeline", "--profile", "full", "train")


def eval_() -> None:
    run(PY, "-m", "canguard.pipeline", "--profile", "full", "eval")


def dashboard() -> None:
    run(PY, "-m", "streamlit", "run", "app/dashboard.py")


def all_() -> None:
    run(PY, "-m", "canguard.pipeline", "--profile", "full", "all")


def audit() -> None:
    lint()
    run(PY, "-m", "pytest", "--cov=canguard", "--cov-report=term")
    run(PY, "scripts/audit_checks.py")


TASKS = {
    "setup": setup, "lint": lint, "test": test, "quick": quick, "data": data, "train": train,
    "eval": eval_, "dashboard": dashboard, "all": all_, "audit": audit,
}

if __name__ == "__main__":
    names = sys.argv[1:] or ["test"]
    for n in names:
        if n not in TASKS:
            sys.exit(f"unknown task {n!r}; choose from {sorted(TASKS)}")
        TASKS[n]()
