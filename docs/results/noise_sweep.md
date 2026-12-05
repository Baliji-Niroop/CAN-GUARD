> SIMULATED DATA: all results come from a vehicle simulator, not a real car.

## Sensor-noise sensitivity

Test runs regenerated with sensor noise x k; detector calibrated at x1.

|   noise_scale |   recall_all |   recall_attack |   recall_fault |   fa_per_h_normal |   macro_f1_4class |   attack_vs_fault_macro_f1 |   culprit_top1_single |
|--------------:|-------------:|----------------:|---------------:|------------------:|------------------:|---------------------------:|----------------------:|
|         0.500 |        0.853 |           0.908 |          0.797 |             0.291 |             0.712 |                      0.745 |                 0.721 |
|         1.000 |        0.853 |           0.908 |          0.797 |             0.291 |             0.745 |                      0.738 |                 0.747 |
|         1.500 |        0.857 |           0.908 |          0.805 |             1.454 |             0.787 |                      0.740 |                 0.742 |
|         2.000 |        0.866 |           0.908 |          0.822 |            22.684 |             0.774 |                      0.733 |                 0.720 |
|         3.000 |        0.958 |           0.950 |          0.966 |           291.695 |             0.500 |                      0.672 |                 0.624 |
