> SIMULATED DATA: all results come from a vehicle simulator, not a real car.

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
