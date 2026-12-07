> SIMULATED DATA: all results come from a vehicle simulator, not a real car.

## Main results (test split)

Recall is per labelled fault/attack scenario; fa_per_h_normal counts unmatched events on normal runs; culprit_top1_single = suspect signal correct on detected single-signal scenarios. physics_only, canguard_dt and canguard_rf share one detector and differ only in classification; timing_only looks at CAN protocol anomalies only.

| system       |   recall_all |   recall_attack |   recall_fault |   event_precision |   f1_detection |   fa_per_h_normal |   ttd_median_s |   macro_f1_4class |   attack_vs_fault_macro_f1 |   culprit_top1_single |
|:-------------|-------------:|----------------:|---------------:|------------------:|---------------:|------------------:|---------------:|------------------:|---------------------------:|----------------------:|
| timing_only  |        0.310 |           0.529 |          0.108 |             1.000 |          0.473 |             0.000 |          0.071 |             0.195 |                      0.455 |               nan     |
| physics_only |        0.887 |           1.000 |          0.784 |             0.953 |          0.919 |             0.000 |          0.156 |             0.179 |                      0.531 |                 0.768 |
| canguard_dt  |        0.887 |           1.000 |          0.784 |             0.953 |          0.919 |             0.000 |          0.156 |             0.721 |                      0.762 |                 0.768 |
| canguard_rf  |        0.887 |           1.000 |          0.784 |             0.953 |          0.919 |             0.000 |          0.156 |             0.897 |                      0.919 |                 0.768 |
