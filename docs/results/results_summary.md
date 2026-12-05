# Results summary (auto-generated)

> **SIMULATED DATA: all results come from a vehicle simulator, not a real car.** Every number below was produced by `make eval` (`python -m canguard.pipeline --profile full eval`) on the **test** split.

Profile: `full` · split: `test` · detector threshold margin (CV on validation): 2.5 · runtime 1119 s.

## Main results (test split)

Detection recall is per labelled fault/attack scenario; FA/h counts unmatched events on normal runs; macro-F1 over matched + unmatched events; culprit metrics on detected single-target scenarios. physics_only, canguard_dt and canguard_rf share the same detector (identical detection columns) and differ only in classification.

| system       |   recall_all |   recall_attack |   recall_fault |   event_precision |   f1_detection |   fa_per_h_normal |   fa_events_normal |   normal_hours |   ttd_median_s |   ttd_p95_s |   macro_f1_4class |   attack_vs_fault_macro_f1 |   benign_attack_rate |   culprit_top1_single |   culprit_top3_single |   culprit_set_single |
|:-------------|-------------:|----------------:|---------------:|------------------:|---------------:|------------------:|-------------------:|---------------:|---------------:|------------:|------------------:|---------------------------:|---------------------:|----------------------:|----------------------:|---------------------:|
| timing_only  |        0.269 |           0.492 |          0.042 |             1.000 |          0.424 |             0.000 |              0.000 |          3.439 |         -0.033 |       0.054 |             0.257 |                      0.596 |                0.097 |               nan     |               nan     |              nan     |
| physics_only |        0.853 |           0.908 |          0.797 |             0.980 |          0.912 |             0.291 |              1.000 |          3.439 |          0.208 |      11.720 |             0.221 |                      0.610 |                0.168 |                 0.766 |                 0.942 |                0.922 |
| canguard_dt  |        0.853 |           0.908 |          0.797 |             0.980 |          0.912 |             0.291 |              1.000 |          3.439 |          0.208 |      11.720 |             0.609 |                      0.677 |                0.023 |                 0.766 |                 0.942 |                0.922 |
| canguard_rf  |        0.853 |           0.908 |          0.797 |             0.980 |          0.912 |             0.291 |              1.000 |          3.439 |          0.208 |      11.720 |             0.751 |                      0.771 |                0.003 |                 0.766 |                 0.942 |                0.922 |
| ml_only      |        0.672 |           0.658 |          0.686 |             0.933 |          0.782 |             2.036 |              7.000 |          3.439 |          0.183 |      29.979 |             0.547 |                      0.664 |                0.026 |               nan     |               nan     |              nan     |

## Confusion matrix — CAN-Guard (random forest), events



|                         |   pred_normal |   pred_fault |   pred_attack |   pred_benign_disturbance |
|:------------------------|--------------:|-------------:|--------------:|--------------------------:|
| true_normal             |             7 |            1 |             0 |                         3 |
| true_fault              |             1 |           96 |            20 |                        17 |
| true_attack             |             0 |           30 |           106 |                         2 |
| true_benign_disturbance |             6 |            8 |             1 |                       244 |

## Confusion matrix — ML-only baseline, events



|                         |   pred_normal |   pred_fault |   pred_attack |   pred_benign_disturbance |
|:------------------------|--------------:|-------------:|--------------:|--------------------------:|
| true_normal             |             0 |            2 |             6 |                        27 |
| true_fault              |             0 |           87 |            48 |                         4 |
| true_attack             |             0 |           34 |            81 |                         2 |
| true_benign_disturbance |             0 |            3 |             8 |                       222 |

## Per-family breakdown — CAN-Guard RF



|                                  |   recall |    ttd |   class_acc_all |   n |   culprit_top1 |   culprit_top3 |   culprit_set |
|:---------------------------------|---------:|-------:|----------------:|----:|---------------:|---------------:|--------------:|
| ('attack', 'constant_offset')    |    0.867 |  0.018 |           0.800 |  15 |          0.923 |          0.923 |         0.923 |
| ('attack', 'coordinated')        |    1.000 |  0.346 |           0.857 |  14 |          0.643 |          1.000 |         0.714 |
| ('attack', 'fixed_value')        |    1.000 |  0.108 |           0.857 |  14 |          0.714 |          0.929 |         0.857 |
| ('attack', 'flooding')           |    1.000 | -0.058 |           1.000 |  16 |          0.938 |          0.938 |         0.938 |
| ('attack', 'ramp')               |    0.667 |  1.205 |           0.133 |  15 |          0.900 |          1.000 |         1.000 |
| ('attack', 'replay')             |    0.824 |  0.005 |           0.765 |  17 |          0.571 |          0.714 |         0.714 |
| ('attack', 'step')               |    0.933 | -0.005 |           0.867 |  15 |          0.571 |          0.857 |         0.857 |
| ('attack', 'suspension')         |    1.000 |  0.017 |           0.857 |  14 |          0.857 |          1.000 |         0.857 |
| ('fault', 'drift')               |    0.800 |  5.638 |           0.533 |  15 |          0.833 |          1.000 |         1.000 |
| ('fault', 'dropout')             |    0.938 |  0.030 |           0.750 |  16 |          0.600 |          0.867 |         0.867 |
| ('fault', 'gain_offset')         |    0.933 |  1.119 |           0.467 |  15 |          0.643 |          1.000 |         0.929 |
| ('fault', 'intermittent_spikes') |    1.000 |  1.954 |           0.538 |  13 |          0.462 |          0.769 |         0.846 |
| ('fault', 'noise_increase')      |    0.357 |  6.556 |           0.286 |  14 |          0.800 |          1.000 |         1.000 |
| ('fault', 'saturation')          |    0.929 |  0.148 |           0.857 |  14 |          0.923 |          1.000 |         0.923 |
| ('fault', 'scale_error')         |    0.688 |  0.426 |           0.500 |  16 |          0.818 |          1.000 |         0.909 |
| ('fault', 'stuck_at')            |    0.733 |  4.361 |           0.600 |  15 |          1.000 |          1.000 |         1.000 |

## Detection recall per family, all systems



|                                  |   timing_only |   physics_only |   canguard_dt |   canguard_rf |   ml_only |
|:---------------------------------|--------------:|---------------:|--------------:|--------------:|----------:|
| ('attack', 'constant_offset')    |         0.467 |          0.867 |         0.867 |         0.867 |     0.467 |
| ('attack', 'coordinated')        |         0.000 |          1.000 |         1.000 |         1.000 |     1.000 |
| ('attack', 'fixed_value')        |         0.357 |          1.000 |         1.000 |         1.000 |     0.929 |
| ('attack', 'flooding')           |         1.000 |          1.000 |         1.000 |         1.000 |     0.000 |
| ('attack', 'ramp')               |         0.000 |          0.667 |         0.667 |         0.667 |     0.533 |
| ('attack', 'replay')             |         0.471 |          0.824 |         0.824 |         0.824 |     0.706 |
| ('attack', 'step')               |         0.600 |          0.933 |         0.933 |         0.933 |     0.733 |
| ('attack', 'suspension')         |         1.000 |          1.000 |         1.000 |         1.000 |     1.000 |
| ('fault', 'drift')               |         0.000 |          0.800 |         0.800 |         0.800 |     0.733 |
| ('fault', 'dropout')             |         0.312 |          0.938 |         0.938 |         0.938 |     1.000 |
| ('fault', 'gain_offset')         |         0.000 |          0.933 |         0.933 |         0.933 |     0.467 |
| ('fault', 'intermittent_spikes') |         0.000 |          1.000 |         1.000 |         1.000 |     0.846 |
| ('fault', 'noise_increase')      |         0.000 |          0.357 |         0.357 |         0.357 |     0.500 |
| ('fault', 'saturation')          |         0.000 |          0.929 |         0.929 |         0.929 |     1.000 |
| ('fault', 'scale_error')         |         0.000 |          0.688 |         0.688 |         0.688 |     0.062 |
| ('fault', 'stuck_at')            |         0.000 |          0.733 |         0.733 |         0.733 |     0.933 |

## Benign look-alikes — CAN-Guard RF

alarm_rate = share of benign windows with a matched event; attack_classified_rate = share with any matched event classified attack (must stay low).

| family             |   n_scenarios |   n_runs |   alarm_rate |   attack_classified_rate |
|:-------------------|--------------:|---------:|-------------:|-------------------------:|
| abs_braking        |        18.000 |   13.000 |        0.889 |                    0.000 |
| clutch_slip        |       184.000 |   13.000 |        0.478 |                    0.000 |
| frame_loss         |        41.000 |   13.000 |        0.732 |                    0.000 |
| low_mu_spin        |        18.000 |   11.000 |        0.833 |                    0.056 |
| payload_change     |        13.000 |   13.000 |        1.000 |                    0.000 |
| speed_bump         |        23.000 |    8.000 |        0.696 |                    0.000 |
| tyre_radius_change |        13.000 |   13.000 |        1.000 |                    0.000 |
| ALL (run level)    |       310.000 |   91.000 |        0.923 |                    0.011 |

## Attacker levels — CAN-Guard RF



| level            |      n |   recall |   classified_attack |   ttd_median |   timing_only_recall |   ml_only_recall |
|:-----------------|-------:|---------:|--------------------:|-------------:|---------------------:|-----------------:|
| A1               | 45.000 |    0.933 |               0.933 |       -0.048 |                1.000 |            0.356 |
| A2               | 61.000 |    0.869 |               0.623 |        0.138 |                0.230 |            0.803 |
| A3               | 14.000 |    1.000 |               0.857 |        0.346 |                0.000 |            1.000 |
| A2_single_signal | 43.000 |    0.837 |             nan     |      nan     |              nan     |          nan     |

## A3 (coordinated) — which checks fire

24 matched events on 14 A3 scenarios.

|              |   events_with_check |   share_of_A3_events |
|:-------------|--------------------:|---------------------:|
| pedal_accel  |              23.000 |                0.958 |
| wheel_axle   |              11.000 |                0.458 |
| engine_wheel |               8.000 |                0.333 |
| speed_accel  |               6.000 |                0.250 |
| steer_yaw    |               1.000 |                0.042 |

## Held-out families (ramp, replay, drift) — models retrained without them

CAN-Guard detection is unsupervised (calibrated on normal data) so its recall does not depend on training families; classification and the ML-only detector do.

|                           |      n |   recall |   class_acc |
|:--------------------------|-------:|---------:|------------:|
| ('canguard_rf', 'drift')  | 15.000 |    0.800 |       0.533 |
| ('canguard_rf', 'ramp')   | 15.000 |    0.667 |       0.000 |
| ('canguard_rf', 'replay') | 17.000 |    0.824 |       0.706 |
| ('canguard_dt', 'drift')  | 15.000 |    0.800 |       0.667 |
| ('canguard_dt', 'ramp')   | 15.000 |    0.667 |       0.067 |
| ('canguard_dt', 'replay') | 17.000 |    0.824 |       0.647 |
| ('ml_only', 'drift')      | 15.000 |    0.800 |       0.400 |
| ('ml_only', 'ramp')       | 15.000 |    0.533 |       0.267 |
| ('ml_only', 'replay')     | 17.000 |    0.765 |       0.294 |

## Runtime (single process, desktop CPU, Python)

Indicative only; not an embedded-feasibility claim.

|                             |       value |
|:----------------------------|------------:|
| frames_processed            |  904068.000 |
| analysis_seconds            |       0.806 |
| frames_per_second           | 1121434.117 |
| classification_ms_per_event |      22.109 |

## Ablation — remove one check

Each row re-calibrates thresholds on validation-normal data without that check; the classifier is the main model.

| removed_check         |   recall_all |   recall_attack |   recall_fault |   fa_per_h_normal |   macro_f1_4class |   attack_vs_fault_macro_f1 |   culprit_top1_single |
|:----------------------|-------------:|----------------:|---------------:|------------------:|------------------:|---------------------------:|----------------------:|
| wheel_front_lr        |        0.849 |           0.908 |          0.788 |             0.000 |             0.755 |                      0.775 |                 0.765 |
| wheel_rear_lr         |        0.853 |           0.908 |          0.797 |             0.291 |             0.748 |                      0.766 |                 0.766 |
| wheel_axle            |        0.853 |           0.908 |          0.797 |             0.291 |             0.749 |                      0.771 |                 0.766 |
| engine_wheel          |        0.832 |           0.900 |          0.763 |             0.291 |             0.749 |                      0.760 |                 0.807 |
| speed_accel           |        0.853 |           0.908 |          0.797 |             0.291 |             0.725 |                      0.791 |                 0.766 |
| steer_yaw             |        0.815 |           0.908 |          0.720 |             0.291 |             0.729 |                      0.768 |                 0.793 |
| pedal_accel           |        0.782 |           0.833 |          0.729 |             0.291 |             0.762 |                      0.794 |                 0.787 |
| timing (all messages) |        0.761 |           0.750 |          0.771 |             0.291 |             0.743 |                      0.761 |                 0.767 |

## Missing-signal robustness

Signal/message removed at inference; dependent checks are masked. Scenarios targeting the removed signal remain in the denominator.

| missing         |   recall_all |   recall_attack |   recall_fault |   fa_per_h_normal |   macro_f1_4class |   attack_vs_fault_macro_f1 |   culprit_top1_single |
|:----------------|-------------:|----------------:|---------------:|------------------:|------------------:|---------------------------:|----------------------:|
| whl_spd_fl      |        0.697 |           0.825 |          0.568 |             0.000 |             0.763 |                      0.748 |                 0.636 |
| whl_spd_fr      |        0.697 |           0.825 |          0.568 |             0.000 |             0.767 |                      0.748 |                 0.636 |
| whl_spd_rl      |        0.483 |           0.650 |          0.314 |             0.000 |             0.620 |                      0.675 |                 0.557 |
| whl_spd_rr      |        0.483 |           0.650 |          0.314 |             0.000 |             0.620 |                      0.675 |                 0.557 |
| eng_rpm         |        0.727 |           0.800 |          0.653 |             0.291 |             0.784 |                      0.808 |                 0.838 |
| gear            |        0.727 |           0.800 |          0.653 |             0.291 |             0.784 |                      0.808 |                 0.838 |
| throttle_pct    |        0.782 |           0.833 |          0.729 |             0.291 |             0.746 |                      0.788 |                 0.816 |
| brake_press     |        0.782 |           0.833 |          0.729 |             0.291 |             0.743 |                      0.792 |                 0.816 |
| steer_angle     |        0.815 |           0.908 |          0.720 |             0.291 |             0.747 |                      0.748 |                 0.772 |
| accel_x         |        0.693 |           0.742 |          0.644 |             0.291 |             0.724 |                      0.826 |                 0.736 |
| yaw_rate        |        0.769 |           0.875 |          0.661 |             0.000 |             0.754 |                      0.703 |                 0.511 |
| msg:WheelSpeeds |        0.202 |           0.367 |          0.034 |             0.000 |             0.582 |                      0.716 |                 0.808 |
| msg:EngineData  |        0.668 |           0.683 |          0.653 |             0.291 |             0.778 |                      0.799 |                 0.835 |
| msg:Pedals      |        0.744 |           0.775 |          0.712 |             0.291 |             0.715 |                      0.775 |                 0.824 |
| msg:Steering    |        0.761 |           0.800 |          0.720 |             0.291 |             0.761 |                      0.753 |                 0.750 |
| msg:Dynamics    |        0.445 |           0.592 |          0.297 |             0.000 |             0.616 |                      0.673 |                 0.573 |

## Sensor-noise sensitivity

Test runs regenerated with sensor noise x k; detector calibrated at x1.

|   noise_scale |   recall_all |   recall_attack |   recall_fault |   fa_per_h_normal |   macro_f1_4class |   attack_vs_fault_macro_f1 |   culprit_top1_single |
|--------------:|-------------:|----------------:|---------------:|------------------:|------------------:|---------------------------:|----------------------:|
|         0.500 |        0.853 |           0.908 |          0.797 |             0.291 |             0.750 |                      0.765 |                 0.760 |
|         1.000 |        0.853 |           0.908 |          0.797 |             0.291 |             0.751 |                      0.771 |                 0.766 |
|         1.500 |        0.857 |           0.908 |          0.805 |             1.454 |             0.794 |                      0.767 |                 0.761 |
|         2.000 |        0.866 |           0.908 |          0.822 |            22.684 |             0.786 |                      0.741 |                 0.739 |
|         3.000 |        0.958 |           0.950 |          0.966 |           291.695 |             0.514 |                      0.674 |                 0.646 |

## Parameter mismatch

Simulator uses perturbed parameters (ECU converts wheel speed with the true radius); detector keeps nominal values.

| mismatch          |   recall_all |   recall_attack |   recall_fault |   fa_per_h_normal |   macro_f1_4class |   attack_vs_fault_macro_f1 |   culprit_top1_single |
|:------------------|-------------:|----------------:|---------------:|------------------:|------------------:|---------------------------:|----------------------:|
| tyre_radius x0.94 |        0.937 |           0.942 |          0.932 |           117.492 |             0.551 |                      0.626 |                 0.431 |
| tyre_radius x0.97 |        0.912 |           0.925 |          0.898 |            54.965 |             0.699 |                      0.688 |                 0.583 |
| tyre_radius x1.03 |        0.887 |           0.917 |          0.856 |            41.588 |             0.724 |                      0.730 |                 0.644 |
| tyre_radius x1.06 |        0.929 |           0.942 |          0.915 |            98.007 |             0.604 |                      0.651 |                 0.442 |
| final_drive x0.98 |        0.853 |           0.908 |          0.797 |            21.230 |             0.808 |                      0.786 |                 0.740 |
| final_drive x1.02 |        0.870 |           0.908 |          0.831 |            15.704 |             0.782 |                      0.734 |                 0.690 |

## Stealth (A3) analysis

Same test runs and fake trajectories; A3+ additionally models tyre slip and spoofs throttle/brake with the exact inverse of the detector's nominal pedal model. Only the steering stays genuine, and the fake yaw is derived from it.

| variant                          |   n |   recall |   classified_attack |   ttd_median_s | checks_firing                                                             |
|:---------------------------------|----:|---------:|--------------------:|---------------:|:--------------------------------------------------------------------------|
| A3                               |  14 |    1.000 |               0.857 |          0.346 | pedal_accel:23, wheel_axle:11, engine_wheel:8, speed_accel:6, steer_yaw:1 |
| A3+ (slip-aware, pedals spoofed) |  14 |    1.000 |               0.429 |          1.719 | pedal_accel:12, engine_wheel:7, speed_accel:7, steer_yaw:1, wheel_axle:1  |

## Failure gallery (worst 10 mistakes)

Plots: docs/results/failures/*.png

|   rank | error                | run_id          | family          | level   | targets                |   duration_s | plot                    | note                                                                                           |
|-------:|:---------------------|:----------------|:----------------|:--------|:-----------------------|-------------:|:------------------------|:-----------------------------------------------------------------------------------------------|
|      0 | missed attack        | full_test_00100 | replay          | A2      | eng_rpm|gear|clutch_sw |       57.200 | failures/failure_00.png | replayed values were physically plausible for the current driving state                        |
|      1 | missed attack        | full_test_00320 | replay          | A1      | eng_rpm|gear|clutch_sw |       26.900 | failures/failure_01.png | replayed values were physically plausible for the current driving state                        |
|      2 | missed attack        | full_test_00359 | constant_offset | A2      | brake_press            |       15.100 | failures/failure_02.png | spoof magnitude/slope stayed within calibrated residual noise or was absorbed by bias tracking |
|      3 | attack called fault  | full_test_00138 | ramp            | A2      | brake_press            |       56.500 | failures/failure_03.png | checks=pedal_accel; flatness=0.11; onset=0.05; noise_ratio=0.60                                |
|      4 | attack called fault  | full_test_00130 | ramp            | A2      | yaw_rate               |       46.200 | failures/failure_04.png | checks=wheel_front_lr|wheel_rear_lr|steer_yaw; flatness=0.04; onset=0.01; noise_ratio=8.78     |
|      5 | attack called fault  | full_test_00266 | ramp            | A2      | whl_spd_fr             |       39.700 | failures/failure_05.png | checks=wheel_front_lr|wheel_axle|engine_wheel; flatness=0.17; onset=0.03; noise_ratio=1.95     |
|      6 | fault called attack  | full_test_00116 | stuck_at        |         | throttle_pct           |       54.500 | failures/failure_06.png | checks=pedal_accel; flatness=0.46; onset=0.03; noise_ratio=0.63                                |
|      7 | fault called attack  | full_test_00308 | saturation      |         | eng_rpm                |       53.700 | failures/failure_07.png | checks=engine_wheel|pedal_accel; flatness=1.00; onset=1.01; noise_ratio=2.41                   |
|      8 | fault called attack  | full_test_00115 | gain_offset     |         | eng_rpm                |       52.100 | failures/failure_08.png | checks=engine_wheel|pedal_accel; flatness=1.00; onset=0.08; noise_ratio=1.73                   |
|      9 | benign called attack | full_test_00300 | low_mu_spin     |         |                        |        4.800 | failures/failure_09.png | checks=wheel_front_lr|wheel_axle; flatness=0.18; onset=0.98; noise_ratio=3.91                  |
