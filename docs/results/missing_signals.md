> SIMULATED DATA: all results come from a vehicle simulator, not a real car.

## Missing-signal robustness

Signal/message removed at inference; dependent checks are masked. Scenarios targeting the removed signal remain in the denominator.

| missing         |   recall_all |   recall_attack |   recall_fault |   fa_per_h_normal |   macro_f1_4class |   attack_vs_fault_macro_f1 |   culprit_top1_single |
|:----------------|-------------:|----------------:|---------------:|------------------:|------------------:|---------------------------:|----------------------:|
| whl_spd_fl      |        0.697 |           0.825 |          0.568 |             0.000 |             0.781 |                      0.697 |                 0.602 |
| whl_spd_fr      |        0.697 |           0.825 |          0.568 |             0.000 |             0.735 |                      0.693 |                 0.602 |
| whl_spd_rl      |        0.483 |           0.650 |          0.314 |             0.000 |             0.622 |                      0.685 |                 0.557 |
| whl_spd_rr      |        0.483 |           0.650 |          0.314 |             0.000 |             0.622 |                      0.685 |                 0.557 |
| eng_rpm         |        0.727 |           0.800 |          0.653 |             0.291 |             0.797 |                      0.797 |                 0.785 |
| gear            |        0.727 |           0.800 |          0.653 |             0.291 |             0.797 |                      0.797 |                 0.785 |
| throttle_pct    |        0.782 |           0.833 |          0.729 |             0.291 |             0.743 |                      0.772 |                 0.773 |
| brake_press     |        0.782 |           0.833 |          0.729 |             0.291 |             0.712 |                      0.768 |                 0.773 |
| steer_angle     |        0.815 |           0.908 |          0.720 |             0.291 |             0.759 |                      0.746 |                 0.752 |
| accel_x         |        0.693 |           0.742 |          0.644 |             0.291 |             0.729 |                      0.816 |                 0.736 |
| yaw_rate        |        0.769 |           0.875 |          0.661 |             0.000 |             0.769 |                      0.694 |                 0.534 |
| msg:WheelSpeeds |        0.202 |           0.367 |          0.034 |             0.000 |             0.628 |                      0.801 |                 0.808 |
| msg:EngineData  |        0.668 |           0.683 |          0.653 |             0.291 |             0.791 |                      0.787 |                 0.780 |
| msg:Pedals      |        0.744 |           0.775 |          0.712 |             0.291 |             0.713 |                      0.768 |                 0.779 |
| msg:Steering    |        0.761 |           0.800 |          0.720 |             0.291 |             0.767 |                      0.750 |                 0.727 |
| msg:Dynamics    |        0.445 |           0.592 |          0.297 |             0.000 |             0.673 |                      0.678 |                 0.573 |
