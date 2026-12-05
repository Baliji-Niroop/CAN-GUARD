> SIMULATED DATA: all results come from a vehicle simulator, not a real car.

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
