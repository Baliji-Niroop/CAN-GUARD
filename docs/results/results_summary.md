# Results summary (auto-generated)

> **SIMULATED DATA: all results come from a vehicle simulator, not a real car.** Every number below was produced by `make eval` (`python -m canguard.pipeline --profile full eval`) on the **test** split.

Profile: `full` · split: `test` · runtime 1 s.

## Main results (test split)

Recall is per labelled fault/attack scenario; fa_per_h_normal counts unmatched events on normal runs; culprit_top1_single = suspect signal correct on detected single-signal scenarios. physics_only, canguard_dt and canguard_rf share one detector and differ only in classification; timing_only looks at CAN protocol anomalies only.

| system       |   recall_all |   recall_attack |   recall_fault |   event_precision |   f1_detection |   fa_per_h_normal |   ttd_median_s |   macro_f1_4class |   attack_vs_fault_macro_f1 |   culprit_top1_single |
|:-------------|-------------:|----------------:|---------------:|------------------:|---------------:|------------------:|---------------:|------------------:|---------------------------:|----------------------:|
| timing_only  |        0.310 |           0.529 |          0.108 |             1.000 |          0.473 |             0.000 |          0.071 |             0.195 |                      0.455 |               nan     |
| physics_only |        0.887 |           1.000 |          0.784 |             0.953 |          0.919 |             0.000 |          0.156 |             0.179 |                      0.531 |                 0.768 |
| canguard_dt  |        0.887 |           1.000 |          0.784 |             0.953 |          0.919 |             0.000 |          0.156 |             0.721 |                      0.762 |                 0.768 |
| canguard_rf  |        0.887 |           1.000 |          0.784 |             0.953 |          0.919 |             0.000 |          0.156 |             0.897 |                      0.919 |                 0.768 |

## Confusion matrix: CAN-Guard (random forest), events



|                         |   pred_normal |   pred_fault |   pred_attack |   pred_benign_disturbance |
|:------------------------|--------------:|-------------:|--------------:|--------------------------:|
| true_normal             |            16 |            0 |             0 |                         0 |
| true_fault              |             0 |           70 |             3 |                         6 |
| true_attack             |             0 |            3 |            39 |                         1 |
| true_benign_disturbance |             7 |            4 |             0 |                       188 |

## Per-family breakdown: CAN-Guard RF



|                               |   recall |   ttd |   class_acc_all |   n |   culprit_top1 |   culprit_top3 |   culprit_set |
|:------------------------------|---------:|------:|----------------:|----:|---------------:|---------------:|--------------:|
| ('attack', 'constant_offset') |    1.000 | 0.086 |           0.900 |  10 |          0.800 |          0.800 |         0.800 |
| ('attack', 'fixed_value')     |    1.000 | 0.032 |           1.000 |   8 |          0.875 |          0.875 |         1.000 |
| ('attack', 'replay')          |    1.000 | 0.052 |           1.000 |   8 |          0.875 |          0.875 |         0.875 |
| ('attack', 'step')            |    1.000 | 0.073 |           1.000 |   8 |          0.750 |          0.875 |         0.750 |
| ('fault', 'drift')            |    0.889 | 7.225 |           0.667 |   9 |          0.875 |          1.000 |         1.000 |
| ('fault', 'dropout')          |    0.875 | 0.109 |           0.750 |   8 |          0.429 |          0.857 |         0.857 |
| ('fault', 'noise_increase')   |    0.800 | 5.397 |           0.600 |  10 |          0.625 |          1.000 |         1.000 |
| ('fault', 'stuck_at')         |    0.600 | 6.480 |           0.400 |  10 |          1.000 |          1.000 |         1.000 |
