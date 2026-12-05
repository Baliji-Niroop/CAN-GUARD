<!-- nav -->
[Docs index](../README.md)

# AUDIT (Phase 10) — 2026-12-05

Adversarial review of CAN-Guard. All results are SIMULATED. Evidence = command + output file.

## A. Reproducibility
| Check | Evidence | Result |
|---|---|---|
| Fresh clone + new venv, README only | `git clone` into a scratch dir, `python -m venv .venv`, `python tasks.py setup quick`, `pytest tests/test_dashboard.py` | `QUICK_EXIT 0`, `DASH_EXIT 0` (data 6 s, train 6 s, eval 117 s) |
| Same seed → identical data across environments | fresh-clone `data/quick/manifest.csv` (frame content hashes) vs repo | identical |
| Same seed → identical results across environments | fresh-clone `docs/results/quick/main_results.csv` vs repo | identical |
| Same seed → identical frames (full profile) | `scripts/audit_checks.py` → `docs/results/audit_checks.md` §A | 4/4 runs: build 1 = build 2 = manifest hash |
| Different seeds → similar results | `audit_checks.md` seed stability: val vs test | recall 0.879 vs 0.853; FA/h 0.00 vs 0.29; attack-vs-fault F1 0.782 vs 0.771 |
| Pinned deps, no absolute paths | `requirements-lock.txt`; `audit_checks.md` path scan | lock pinned; **finding M3** (editable absolute path in lock) fixed; no absolute paths in code |
| `make dashboard` works | `docs/guides/dashboard.md`; AppTest tests; manual browser session (Replay, Stream ~32 k frames on the virtual bus, Benign demo) | no exceptions / no server errors |

## B. Scientific validity
| Check | Evidence | Result |
|---|---|---|
| Physics equations, units, sign convention | `tests/test_simulator.py`: 5th gear @100 km/h ≈ 2940 rpm; constant-speed straight line; steady-state circle (v_RR−v_RL = ψ̇·t, δ = L/R + K·a_y/g); positive yaw = left turn; truth yaw vs steady-state formula | pass |
| CAN round trip | `tests/test_can_layer.py`: bit-exact vs cantools, quantisation bound, CRC check value 0x4B, batch == virtual-bus stream | pass |
| Leakage: split by run, disjoint seeds | `tests/test_scenarios.py::test_split_seeds_disjoint`, `tests/test_classify.py::test_no_leakage_...` (poisoned val/test labels don't change the model) | pass |
| Thresholds/hyper-parameters on validation only | `detect/detector.py:calibrate_with_cv` uses val-normal runs; classifier calibration on val events; DECISIONS D-024 (dev seeds moved out of test range), D-037/D-038 (test evaluated once; re-run after a crash, deterministic) | ok |
| No feature uses labels | `classify/features.py` reads only decoded frames, residuals and timing | ok |
| Shortcut learning | `audit_checks.md` §B: attack parameters shifted outside training ranges (offsets ×1.7, no exact zeros, lower bad-CRC rate, different replay lags) | attack recall 0.943 → 0.962; classified-attack 0.800 → 0.800 → stable |
| Class balance / per-class metrics | balanced families (60–70 runs each, test asserts); per-class confusion and per-family tables in `docs/results/` | ok |
| A3 stealth analysis matches limitations | `stealth_analysis.csv` vs `08_limitations_and_ethics.md` §5, §10 and README | consistent after fix M2 |

## C. Claims vs evidence
- Every number in README and docs 07/08 traced to `docs/project/CLAIM_LEDGER.md` (C1–C20, N1–N2).
- SIMULATED disclaimers: README banner, dashboard red banner (asserted in a test), every results `.md` header, every
  figure title, `results_summary.md`.
- Related work: all 12 rows VERIFIED with stated caveats; README and docs 00/02 say physics-based detection and
  localization are prior art (SAID, Intel US 11354406, Lesi et al.).

## D. Code quality and safety
- `ruff check src tests scripts app tasks.py`: clean. `pytest`: 88 tests pass. Coverage 77 % overall; physics/checks
  100 %, codec 100 %, frames 100 %, matching 100 %, signature_matrix 95 %, receiver 93 %, metrics covered after fix M1.
- No secrets (`git grep` for key/secret/password/token: only `.gitignore` entry). Largest tracked file 168 kB (PNG);
  data/ and artifacts/ are gitignored (models.joblib is 271 MB locally — never committed).
- Attack-code review (`scenarios/attacks.py`, `can_layer/bus.py`): only manipulates in-memory frame plans of our own
  simulator; the only bus opened is `python-can` `interface="virtual"`; no real-vehicle IDs (IDs are invented 0x0A0–
  0x130), no UDS/OBD tooling. Matches `08_limitations_and_ethics.md`.

## E. Documentation consistency
- Signal names, message IDs, cycle ids, check ids, scenario families: scripted comparison code ↔ docs 04/05/06 — no
  mismatches (04 writes wheel speeds compactly as `whl_spd_fl/fr/rl/rr`).
- Feature names in 06 §6 did not match the code (finding m2) — fixed.
- Mermaid diagrams (03, README) reviewed by hand for syntax; not machine-rendered in this environment (UNVERIFIED
  rendering).
- PROGRESS.md and docs/project/PROJECT_NOTES.md up to date.

## F. Findings
| ID | Severity | Finding | Evidence | Status |
|---|---|---|---|---|
| M1 | Major | `eval/metrics.py` (critical) had 0 % test coverage | coverage report | **Fixed**: `tests/test_metrics.py` (hand-computed toy data) |
| M2 | Major | Demo script claimed "A3+ largely evades"; data: A3+ detected 14/14, 43 % classified attack (after D-039) | `stealth_analysis.csv` | **Fixed** (text corrected; limitation states the measured result; a transient explanation marked UNVERIFIED) |
| M3 | Major | Lock file contained an editable install with an absolute local path | `requirements-lock.txt` | **Fixed** |
| M4 | Major | Detector is fragile to model error and noise: FA 16–117 /h under 2–6 % parameter mismatch, 23 /h at noise ×2 | `parameter_mismatch.csv`, `noise_sweep.csv` | **Known issue, documented prominently** (README limitations, 08 §9). Not tuned after the test run by design; fix = per-vehicle calibration / online parameter estimation (future work) |
| M5 | Major | First final evaluation crashed (OOM, 24 workers) | `eval.log`, D-038 | **Fixed** (pool capped at 8); deterministic re-run |
| m1 | Minor | `at_limit_frac` treats resting 0 % throttle / 0 bar brake as "at limit"; led to odd "(saturation)" text | dashboard benign demo | Explanation text fixed; feature unchanged to keep test results valid; documented in 08 §11 |
| m2 | Minor | Feature names in 06 differed from code | 06 §6 | **Fixed** |
| m3 | Minor | README run-time estimate wrong | `train.log`, `eval.log` | **Fixed** (~5 min data+train, ~22 min eval) |
| m4 | Minor | Ramp attacks almost never classified attack (7 %); noise-increase faults recall 0.36 | `per_family_canguard_rf.csv` | Documented limitation |
| m5 | Minor | CI workflow never executed (no GitHub remote) | `.github/workflows/ci.yml` | Open — UNVERIFIED on GitHub runners |
| m6 | Minor | Quick profile CV margin hits the 5.0 cap (tiny validation set) | fresh-clone train log | Accepted: quick is for CI/demo only |
| n1 | Nit | `split_fraction` in experiment.yaml is realised by a fixed dealing pattern | config comment, D-030 | Documented |

## Second pass (after fixes)
- `ruff` clean; full `pytest` green (88 tests); coverage 77 %.
- Fresh-clone quick pipeline and dashboard tests green; results identical to the repo.
- README/CLAIM_LEDGER/07 §8/08 re-read against `docs/results/*.csv`: numbers match.
- Remaining known issues: M4 (model-error fragility), m1, m4, m5 (CI unverified), mermaid rendering unverified.

## G. UI audit and dashboard rebuild (2026-12-06)
Trigger: user review rated the dashboard 4/10 (hard to understand, no interpretation, disorganised).

| ID | Severity | Finding | Fix / evidence |
|---|---|---|---|
| U1 | Major | Single crowded page; no explanation of verdicts, charts or controls | Rebuilt as 6 pages (Start, Investigate, Live, Benign, Results, How it works); every control has a `help=` tooltip, every chart a "How to read this" note; each event gets a 6-part interpretation (what was seen → meaning, culprit, confidence, action, ground-truth check). Guide: `docs/guides/dashboard.md` |
| U2 | Major | Culprit engine gave accelerometer offsets no fingerprint on `speed_accel`, and an absolute tie margin listed 11 "joint suspects" | Fixed (D-039); classifier re-trained, test split re-evaluated, docs updated from new artifacts |
| U3 | Major | Dependent dropdowns (Type → Drive → Event) kept stale values after the parent filter changed | Widgets keyed on their parent filters; covered by `tests/test_dashboard.py` |
| U4 | Minor | Deprecated `use_container_width` | Replaced by `width="stretch"` |
| U5 | Minor | Tables truncated text; pipeline diagram unreadable in one row | `st.table` (wraps); two-level diagram |
| U6 | Minor | Blank heatmap stretches unexplained (checks switched off when the car is stopped) | Explained in the chart note |
| U7 | Nit | Cluttered sidebar legend; awkward benign summary wording; developer "Deploy" toolbar | Removed / reworded / `toolbarMode = "minimal"` |

**Charts** (dataviz method): signal-line palette = default slots 1–3, validated all-pairs (worst CVD ΔE 12.6,
normal-vision 23.0; contrast relief via legend + direct labels); one y-axis per chart; recessive grid; hover tooltip on
every chart; verdict colours (status palette) always with icon + text; heatmap = one-hue blue sequential, clipped at
10σ with "3 (unusual)" tick; comparison bars highlight CAN-Guard in blue, others grey.
**Animation:** deliberately none beyond Streamlit spinners (with descriptive text) and the live progress bar; Plotly
transitions disabled — practical over decorative.
**Testing:** `tests/test_dashboard.py` drives every page and control option headlessly (6 tests, all pass); browser
pass at 1280×800 on every page: no exceptions, no horizontal overflow.
**Known UI limits:** layout is desktop-first (not tuned for phones); emoji glyphs depend on the OS font.
