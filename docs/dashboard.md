# Dashboard

> SIMULATED DATA. The red banner at the top of every page says so.

Start: `make dashboard` (or `python tasks.py dashboard`, i.e. `streamlit run app/dashboard.py`). It needs trained
artifacts: `make quick` for the small profile, or `make all` for the full profile (selectable in the sidebar).

## Modes
| Mode | What it shows |
|---|---|
| **Replay** | A saved run (filter by family). Decoded signals with ground-truth windows (light) and detections (dark), residual heatmap (checks × time), verdict timeline, event card with verdict, confidence, plain-language explanation, checks in alarm, timing anomalies, suspect set, culprit ranking chart. |
| **Stream (virtual CAN)** | Builds a run from the chosen cycle/seed and an optional triggered scenario, replays its frames over `python-can`'s `virtual` interface at ×1–×20 speed, and re-analyses the frames received so far once per second. |
| **Benign look-alike demo** | Tyre radius change, ABS braking, speed bump, low-μ spin, clutch slip, frame loss, payload: shows how many events are raised and whether any is classified *attack* (goal: none). |

## Smoke testing
- Automated (headless): `pytest tests/test_dashboard.py` runs Replay, an attack replay and the Benign demo through
  `streamlit.testing.v1.AppTest` and asserts no exception and that the SIMULATED banner is present.
- Manual 5-minute session (done 2026-12-05 on the quick profile, no server errors in the Streamlit log): Replay of a
  normal and a `constant_offset` run, Stream mode with a `stuck_at` fault (≈32 k frames over the virtual bus),
  Benign demo with `tyre_radius_change`.

## Screenshots (manual steps)
No headless-browser dependency is shipped, so screenshots are taken by hand:
1. `make dashboard`, open http://localhost:8501.
2. Replay → filter `constant_offset` → first run → screenshot the signals + event card.
3. Benign look-alike demo → `abs_braking` → screenshot.
4. Stream → trigger `constant_offset (A2 attack)` on `whl_spd_rl` → screenshot while the event appears.
Save them under `docs/results/screenshots/` if you want them in the README.
