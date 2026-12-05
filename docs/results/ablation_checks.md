> SIMULATED DATA: all results come from a vehicle simulator, not a real car.

## Ablation — remove one check

Each row re-calibrates thresholds on validation-normal data without that check; the classifier is the main model.

| removed_check         |   recall_all |   recall_attack |   recall_fault |   fa_per_h_normal |   macro_f1_4class |   attack_vs_fault_macro_f1 |   culprit_top1_single |
|:----------------------|-------------:|----------------:|---------------:|------------------:|------------------:|---------------------------:|----------------------:|
| wheel_front_lr        |        0.849 |           0.908 |          0.788 |             0.000 |             0.746 |                      0.744 |                 0.745 |
| wheel_rear_lr         |        0.853 |           0.908 |          0.797 |             0.291 |             0.743 |                      0.734 |                 0.753 |
| wheel_axle            |        0.853 |           0.908 |          0.797 |             0.291 |             0.744 |                      0.748 |                 0.747 |
| engine_wheel          |        0.832 |           0.900 |          0.763 |             0.291 |             0.761 |                      0.739 |                 0.787 |
| speed_accel           |        0.853 |           0.908 |          0.797 |             0.291 |             0.718 |                      0.752 |                 0.740 |
| steer_yaw             |        0.815 |           0.908 |          0.720 |             0.291 |             0.730 |                      0.735 |                 0.772 |
| pedal_accel           |        0.782 |           0.833 |          0.729 |             0.291 |             0.753 |                      0.760 |                 0.773 |
| timing (all messages) |        0.761 |           0.750 |          0.771 |             0.291 |             0.736 |                      0.724 |                 0.740 |
