"""Smoke test: the package imports and carries the simulated-data notice."""

import canguard


def test_package_imports():
    assert canguard.__version__
    assert "SIMULATED" in canguard.SIMULATED_DATA_NOTICE


def test_worker_pool_is_capped(monkeypatch):
    import os

    from canguard.utils.config import default_workers

    monkeypatch.setattr(os, "cpu_count", lambda: 64)
    assert default_workers(None) == 8
    assert default_workers(3) == 3
    monkeypatch.setattr(os, "cpu_count", lambda: 1)
    assert default_workers(None) == 1
