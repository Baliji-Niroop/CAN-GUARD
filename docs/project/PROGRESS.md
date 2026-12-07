# PROGRESS

## 2026-12-07: scope reduced to a B.Tech-level project (branch `btech-medium`)
- Cut: flooding, suspension, coordinated (A3) and ramp attacks; spikes, scale-error, saturation and gain-offset
  faults; `arterial` and `wltc_like` cycles; ML-only baseline; ablations, stress tests, held-out families, failure
  gallery, audit scripts; live, benign and how-it-works dashboard pages; 10 design docs and the claim ledger.
- Kept: simulator, CAN layer, 7 physics checks, EWMA+CUSUM detector, culprit engine, decision tree and random
  forest, timing-only and rules baselines, 7 benign look-alikes, 2-page dashboard.
- Added: `docs/REPORT.md`, `docs/VIVA_QA.md`.
- Full profile reduced to 100 normal + 600 scenario drives. Full run takes about 2 min.
- Verified: 83 tests pass; `quick` and `full` pipelines run; results regenerated in `docs/results/`.
- Environment: Smart App Control blocked scipy/pandas compiled files; turned off by the user. `.venv` is Python 3.12.10.
- Not done: dashboard not opened in a browser this session; no confidence intervals on results.
