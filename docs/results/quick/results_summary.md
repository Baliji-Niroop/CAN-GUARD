# Results summary (auto-generated)

> **SIMULATED DATA: all results come from a vehicle simulator, not a real car.** Every number below was produced by `make eval` (`python -m canguard.pipeline --profile quick eval`) on the **test** split.

Profile: `quick` · split: `test` · detector threshold margin (CV on validation): 5.0 · runtime 102 s.

## Main results (test split)

Detection recall is per labelled fault/attack scenario; FA/h counts unmatched events on normal runs; macro-F1 over matched + unmatched events; culprit metrics on detected single-target scenarios. physics_only, canguard_dt and canguard_rf share the same detector (identical detection columns) and differ only in classification.

| system       |   recall_all |   recall_attack |   recall_fault |   event_precision |   f1_detection |   fa_per_h_normal |   fa_events_normal |   normal_hours |   ttd_median_s |   ttd_p95_s |   macro_f1_4class |   attack_vs_fault_macro_f1 |   benign_attack_rate |   culprit_top1_single |   culprit_top3_single |   culprit_set_single |
|:-------------|-------------:|----------------:|---------------:|------------------:|---------------:|------------------:|-------------------:|---------------:|---------------:|------------:|------------------:|---------------------------:|---------------------:|----------------------:|----------------------:|---------------------:|
| timing_only  |        0.167 |           0.333 |          0.000 |             1.000 |          0.286 |             0.000 |              0.000 |          0.127 |          0.008 |       0.008 |             0.250 |                      0.500 |                0.000 |               nan     |               nan     |              nan     |
| physics_only |        0.833 |           1.000 |          0.667 |             1.000 |          0.909 |             0.000 |              0.000 |          0.127 |          3.084 |      31.533 |             0.294 |                      0.804 |                0.120 |                 0.750 |                 0.750 |                1.000 |
| canguard_dt  |        0.833 |           1.000 |          0.667 |             1.000 |          0.909 |             0.000 |              0.000 |          0.127 |          3.084 |      31.533 |             0.185 |                      0.243 |                0.120 |                 0.750 |                 0.750 |                1.000 |
| canguard_rf  |        0.833 |           1.000 |          0.667 |             1.000 |          0.909 |             0.000 |              0.000 |          0.127 |          3.084 |      31.533 |             0.342 |                      0.361 |                0.040 |                 0.750 |                 0.750 |                1.000 |
| ml_only      |        0.500 |           0.333 |          0.667 |             1.000 |          0.667 |             0.000 |              0.000 |          0.127 |         26.884 |      49.167 |             0.071 |                      0.143 |                0.000 |               nan     |               nan     |              nan     |

## Confusion matrix — CAN-Guard (random forest), events



|                         |   pred_normal |   pred_fault |   pred_attack |   pred_benign_disturbance |
|:------------------------|--------------:|-------------:|--------------:|--------------------------:|
| true_normal             |             0 |            0 |             0 |                         0 |
| true_fault              |             0 |            1 |             2 |                         4 |
| true_attack             |             0 |            1 |             2 |                         1 |
| true_benign_disturbance |             0 |            0 |             1 |                         7 |

## Confusion matrix — ML-only baseline, events



|                         |   pred_normal |   pred_fault |   pred_attack |   pred_benign_disturbance |
|:------------------------|--------------:|-------------:|--------------:|--------------------------:|
| true_normal             |             0 |            0 |             0 |                         0 |
| true_fault              |             0 |            1 |             0 |                         4 |
| true_attack             |             0 |            1 |             0 |                         0 |
| true_benign_disturbance |             0 |            0 |             0 |                         0 |

## Per-family breakdown — CAN-Guard RF



|                             |   recall |     ttd |   class_acc_all |   n |   culprit_top1 |   culprit_top3 |   culprit_set |
|:----------------------------|---------:|--------:|----------------:|----:|---------------:|---------------:|--------------:|
| ('attack', 'coordinated')   |    1.000 |   0.246 |           1.000 |   1 |          1.000 |          1.000 |         1.000 |
| ('attack', 'ramp')          |    1.000 |  36.333 |           0.000 |   1 |          1.000 |          1.000 |         1.000 |
| ('attack', 'step')          |    1.000 |   0.008 |           0.000 |   1 |          1.000 |          1.000 |         1.000 |
| ('fault', 'dropout')        |    1.000 |   3.084 |           0.000 |   1 |          0.000 |          0.000 |         1.000 |
| ('fault', 'noise_increase') |    1.000 |  12.335 |           0.000 |   1 |          1.000 |          1.000 |         1.000 |
| ('fault', 'scale_error')    |    0.000 | nan     |           0.000 |   1 |        nan     |        nan     |       nan     |

## Detection recall per family, all systems



|                             |   timing_only |   physics_only |   canguard_dt |   canguard_rf |   ml_only |
|:----------------------------|--------------:|---------------:|--------------:|--------------:|----------:|
| ('attack', 'coordinated')   |         0.000 |          1.000 |         1.000 |         1.000 |     0.000 |
| ('attack', 'ramp')          |         0.000 |          1.000 |         1.000 |         1.000 |     1.000 |
| ('attack', 'step')          |         1.000 |          1.000 |         1.000 |         1.000 |     0.000 |
| ('fault', 'dropout')        |         0.000 |          1.000 |         1.000 |         1.000 |     1.000 |
| ('fault', 'noise_increase') |         0.000 |          1.000 |         1.000 |         1.000 |     1.000 |
| ('fault', 'scale_error')    |         0.000 |          0.000 |         0.000 |         0.000 |     0.000 |

## Benign look-alikes — CAN-Guard RF

alarm_rate = share of benign windows with a matched event; attack_classified_rate = share with any matched event classified attack (must stay low).

| family             |   n_scenarios |   n_runs |   alarm_rate |   attack_classified_rate |
|:-------------------|--------------:|---------:|-------------:|-------------------------:|
| clutch_slip        |        23.000 |    1.000 |        0.217 |                    0.000 |
| payload_change     |         1.000 |    1.000 |        1.000 |                    1.000 |
| tyre_radius_change |         1.000 |    1.000 |        1.000 |                    0.000 |
| ALL (run level)    |        25.000 |    3.000 |        1.000 |                    0.333 |

## Attacker levels — CAN-Guard RF



| level            |     n |   recall |   classified_attack |   ttd_median |   timing_only_recall |   ml_only_recall |
|:-----------------|------:|---------:|--------------------:|-------------:|---------------------:|-----------------:|
| A1               | 1.000 |    1.000 |               0.000 |        0.008 |                1.000 |            0.000 |
| A2               | 1.000 |    1.000 |               0.000 |       36.333 |                0.000 |            1.000 |
| A3               | 1.000 |    1.000 |               1.000 |        0.246 |                0.000 |            0.000 |
| A2_single_signal | 1.000 |    1.000 |             nan     |      nan     |              nan     |          nan     |

## A3 (coordinated) — which checks fire

1 matched events on 1 A3 scenarios.

|              |   events_with_check |   share_of_A3_events |
|:-------------|--------------------:|---------------------:|
| wheel_axle   |               1.000 |                1.000 |
| engine_wheel |               1.000 |                1.000 |
| pedal_accel  |               1.000 |                1.000 |

## Held-out families (ramp, replay, drift) — models retrained without them

CAN-Guard detection is unsupervised (calibrated on normal data) so its recall does not depend on training families; classification and the ML-only detector do.

|                         |     n |   recall |   class_acc |
|:------------------------|------:|---------:|------------:|
| ('canguard_rf', 'ramp') | 1.000 |    1.000 |       0.000 |
| ('canguard_dt', 'ramp') | 1.000 |    1.000 |       0.000 |
| ('ml_only', 'ramp')     | 1.000 |    0.000 |       0.000 |

## Runtime (single process, desktop CPU, Python)

Indicative only; not an embedded-feasibility claim.

|                             |      value |
|:----------------------------|-----------:|
| frames_processed            | 282287.000 |
| analysis_seconds            |      0.283 |
| frames_per_second           | 998815.731 |
| classification_ms_per_event |     12.413 |

## Ablation — remove one check

Each row re-calibrates thresholds on validation-normal data without that check; the classifier is the main model.

| removed_check         |   recall_all |   recall_attack |   recall_fault |   fa_per_h_normal |   macro_f1_4class |   attack_vs_fault_macro_f1 |   culprit_top1_single |
|:----------------------|-------------:|----------------:|---------------:|------------------:|------------------:|---------------------------:|----------------------:|
| wheel_front_lr        |        0.667 |           1.000 |          0.333 |             0.000 |             0.400 |                      0.417 |                 0.667 |
| wheel_rear_lr         |        0.833 |           1.000 |          0.667 |             0.000 |             0.342 |                      0.361 |                 0.750 |
| wheel_axle            |        0.833 |           1.000 |          0.667 |             0.000 |             0.387 |                      0.458 |                 0.750 |
| engine_wheel          |        0.833 |           1.000 |          0.667 |             0.000 |             0.292 |                      0.397 |                 0.750 |
| speed_accel           |        0.833 |           1.000 |          0.667 |             0.000 |             0.387 |                      0.458 |                 0.750 |
| steer_yaw             |        0.833 |           1.000 |          0.667 |             0.000 |             0.342 |                      0.361 |                 0.750 |
| pedal_accel           |        0.667 |           1.000 |          0.333 |             0.000 |             0.318 |                      0.286 |                 1.000 |
| timing (all messages) |        0.833 |           1.000 |          0.667 |             0.000 |             0.367 |                      0.411 |                 0.750 |

## Missing-signal robustness

Signal/message removed at inference; dependent checks are masked. Scenarios targeting the removed signal remain in the denominator.

| missing         |   recall_all |   recall_attack |   recall_fault |   fa_per_h_normal |   macro_f1_4class |   attack_vs_fault_macro_f1 |   culprit_top1_single |
|:----------------|-------------:|----------------:|---------------:|------------------:|------------------:|---------------------------:|----------------------:|
| whl_spd_fl      |        0.667 |           1.000 |          0.333 |             0.000 |             0.664 |                      0.900 |                 0.000 |
| whl_spd_fr      |        0.667 |           1.000 |          0.333 |             0.000 |             0.664 |                      0.900 |                 0.000 |
| whl_spd_rl      |        0.500 |           1.000 |          0.000 |             0.000 |             0.375 |                      0.333 |                 1.000 |
| whl_spd_rr      |        0.500 |           1.000 |          0.000 |             0.000 |             0.375 |                      0.333 |                 1.000 |
| eng_rpm         |        0.500 |           0.667 |          0.333 |             0.000 |             0.125 |                      0.000 |                 1.000 |
| gear            |        0.500 |           0.667 |          0.333 |             0.000 |             0.125 |                      0.000 |                 1.000 |
| throttle_pct    |        0.667 |           1.000 |          0.333 |             0.000 |             0.258 |                      0.167 |                 1.000 |
| brake_press     |        0.667 |           1.000 |          0.333 |             0.000 |             0.258 |                      0.167 |                 1.000 |
| steer_angle     |        0.833 |           1.000 |          0.667 |             0.000 |             0.454 |                      0.606 |                 0.750 |
| accel_x         |        0.667 |           1.000 |          0.333 |             0.000 |             0.333 |                      0.333 |                 1.000 |
| yaw_rate        |        0.667 |           1.000 |          0.333 |             0.000 |             0.286 |                      0.273 |                 0.667 |
| msg:WheelSpeeds |        0.167 |           0.333 |          0.000 |             0.000 |             0.250 |                      0.500 |                 1.000 |
| msg:EngineData  |        0.500 |           0.667 |          0.333 |             0.000 |             0.125 |                      0.000 |                 1.000 |
| msg:Pedals      |        0.667 |           1.000 |          0.333 |             0.000 |             0.258 |                      0.167 |                 1.000 |
| msg:Steering    |        0.833 |           1.000 |          0.667 |             0.000 |             0.454 |                      0.606 |                 0.750 |
| msg:Dynamics    |        0.333 |           0.667 |          0.000 |             0.000 |             0.333 |                      0.250 |                 1.000 |

## Sensor-noise sensitivity

Test runs regenerated with sensor noise x k; detector calibrated at x1.

|   noise_scale |   recall_all |   recall_attack |   recall_fault |   fa_per_h_normal |   macro_f1_4class |   attack_vs_fault_macro_f1 |   culprit_top1_single |
|--------------:|-------------:|----------------:|---------------:|------------------:|------------------:|---------------------------:|----------------------:|
|         0.500 |        0.833 |           1.000 |          0.667 |             0.000 |             0.389 |                      0.508 |                 0.750 |
|         1.000 |        0.833 |           1.000 |          0.667 |             0.000 |             0.342 |                      0.361 |                 0.750 |
|         1.500 |        0.833 |           1.000 |          0.667 |             7.853 |             0.358 |                      0.425 |                 0.750 |
|         2.000 |        1.000 |           1.000 |          1.000 |            78.534 |             0.241 |                      0.377 |                 0.600 |
|         3.000 |        1.000 |           1.000 |          1.000 |           400.524 |             0.153 |                      0.273 |                 0.600 |

## Parameter mismatch

Simulator uses perturbed parameters (ECU converts wheel speed with the true radius); detector keeps nominal values.

| mismatch          |   recall_all |   recall_attack |   recall_fault |   fa_per_h_normal |   macro_f1_4class |   attack_vs_fault_macro_f1 |   culprit_top1_single |
|:------------------|-------------:|----------------:|---------------:|------------------:|------------------:|---------------------------:|----------------------:|
| tyre_radius x0.94 |        1.000 |           1.000 |          1.000 |           157.068 |             0.279 |                      0.425 |                 0.200 |
| tyre_radius x0.97 |        1.000 |           1.000 |          1.000 |           133.508 |             0.317 |                      0.518 |                 0.600 |
| tyre_radius x1.03 |        1.000 |           1.000 |          1.000 |            86.387 |             0.327 |                      0.443 |                 0.400 |
| tyre_radius x1.06 |        1.000 |           1.000 |          1.000 |           141.361 |             0.334 |                      0.625 |                 0.400 |
| final_drive x0.98 |        1.000 |           1.000 |          1.000 |            86.387 |             0.349 |                      0.625 |                 0.600 |
| final_drive x1.02 |        1.000 |           1.000 |          1.000 |            70.681 |             0.340 |                      0.500 |                 0.400 |

## Stealth (A3) analysis

Same test runs and fake trajectories; A3+ additionally models tyre slip and spoofs throttle/brake with the exact inverse of the detector's nominal pedal model. Only the steering stays genuine, and the fake yaw is derived from it.

| variant                          |   n |   recall |   classified_attack |   ttd_median_s | checks_firing                               |
|:---------------------------------|----:|---------:|--------------------:|---------------:|:--------------------------------------------|
| A3                               |   1 |    1.000 |               1.000 |          0.246 | wheel_axle:1, engine_wheel:1, pedal_accel:1 |
| A3+ (slip-aware, pedals spoofed) |   1 |    1.000 |               1.000 |          0.246 | wheel_axle:1, engine_wheel:1, pedal_accel:1 |

## Failure gallery (worst 10 mistakes)

Plots: docs/results/failures/*.png

|   rank | error                | run_id           | family         | level   | targets      |   duration_s | plot                    | note                                                                                    |
|-------:|:---------------------|:-----------------|:---------------|:--------|:-------------|-------------:|:------------------------|:----------------------------------------------------------------------------------------|
|      0 | attack called fault  | quick_test_00011 | step           | A1      | accel_x      |       44.800 | failures/failure_00.png | checks=wheel_axle|speed_accel|pedal_accel; flatness=0.00; onset=0.84; noise_ratio=15.86 |
|      1 | fault called attack  | quick_test_00003 | dropout        |         | throttle_pct |       59.700 | failures/failure_01.png | checks=pedal_accel; flatness=0.00; onset=1.00; noise_ratio=32.48                        |
|      2 | benign called attack | quick_test_00005 | payload_change |         |              |      142.500 | failures/failure_02.png | checks=pedal_accel; flatness=0.22; onset=0.12; noise_ratio=0.57                         |
