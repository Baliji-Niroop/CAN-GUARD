"""Smoke test: the package imports and carries the simulated-data notice."""

import canguard


def test_package_imports():
    assert canguard.__version__
    assert "SIMULATED" in canguard.SIMULATED_DATA_NOTICE
