> SIMULATED DATA: all results come from a vehicle simulator, not a real car.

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
