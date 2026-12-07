# Changelog

Format: [Keep a Changelog](https://keepachangelog.com/). Versioning: [SemVer](https://semver.org/).
All results referenced here are from SIMULATED data; see `docs/results/` and `docs/project/CLAIM_LEDGER.md`.

## [Unreleased]
- CI: dependency vulnerability scan (pip-audit) on every push/PR.
- Security note: `models.joblib` is loaded with `joblib.load` (pickle). Load only artifacts produced locally by
  `python -m canguard.pipeline`; never load a model file from an untrusted source.

## [0.1.0]
- Simulator, CAN layer, physics checks, detector, classifier, evaluation and Streamlit dashboard (phases 0-10).
  Details: `docs/project/PROGRESS.md`, `docs/project/DECISIONS.md` (D-040: bug-fix retrain and frozen-test rerun).
