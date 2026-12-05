> SIMULATED DATA: all results come from a vehicle simulator, not a real car.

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
