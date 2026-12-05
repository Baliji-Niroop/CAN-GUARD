> SIMULATED DATA: all results come from a vehicle simulator, not a real car.

## Parameter mismatch

Simulator uses perturbed parameters (ECU converts wheel speed with the true radius); detector keeps nominal values.

| mismatch          |   recall_all |   recall_attack |   recall_fault |   fa_per_h_normal |   macro_f1_4class |   attack_vs_fault_macro_f1 |   culprit_top1_single |
|:------------------|-------------:|----------------:|---------------:|------------------:|------------------:|---------------------------:|----------------------:|
| tyre_radius x0.94 |        1.000 |           1.000 |          1.000 |           157.068 |             0.279 |                      0.425 |                 0.200 |
| tyre_radius x0.97 |        1.000 |           1.000 |          1.000 |           133.508 |             0.317 |                      0.518 |                 0.600 |
| tyre_radius x1.03 |        1.000 |           1.000 |          1.000 |            86.387 |             0.327 |                      0.443 |                 0.400 |
| tyre_radius x1.06 |        1.000 |           1.000 |          1.000 |           141.361 |             0.334 |                      0.625 |                 0.400 |
| final_drive x0.98 |        1.000 |           1.000 |          1.000 |            86.387 |             0.349 |                      0.625 |                 0.600 |
| final_drive x1.02 |        1.000 |           1.000 |          1.000 |            70.681 |             0.340 |                      0.500 |                 0.400 |
