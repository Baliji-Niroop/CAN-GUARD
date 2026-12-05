> SIMULATED DATA: all results come from a vehicle simulator, not a real car.

## Sensor-noise sensitivity

Test runs regenerated with sensor noise x k; detector calibrated at x1.

|   noise_scale |   recall_all |   recall_attack |   recall_fault |   fa_per_h_normal |   macro_f1_4class |   attack_vs_fault_macro_f1 |   culprit_top1_single |
|--------------:|-------------:|----------------:|---------------:|------------------:|------------------:|---------------------------:|----------------------:|
|         0.500 |        0.833 |           1.000 |          0.667 |             0.000 |             0.389 |                      0.508 |                 0.750 |
|         1.000 |        0.833 |           1.000 |          0.667 |             0.000 |             0.342 |                      0.361 |                 0.750 |
|         1.500 |        0.833 |           1.000 |          0.667 |             7.853 |             0.358 |                      0.425 |                 0.750 |
|         2.000 |        1.000 |           1.000 |          1.000 |            78.534 |             0.241 |                      0.377 |                 0.600 |
|         3.000 |        1.000 |           1.000 |          1.000 |           400.524 |             0.153 |                      0.273 |                 0.600 |
