> SIMULATED DATA: all results come from a vehicle simulator, not a real car.

## Parameter mismatch

Simulator uses perturbed parameters (ECU converts wheel speed with the true radius); detector keeps nominal values.

| mismatch          |   recall_all |   recall_attack |   recall_fault |   fa_per_h_normal |   macro_f1_4class |   attack_vs_fault_macro_f1 |   culprit_top1_single |
|:------------------|-------------:|----------------:|---------------:|------------------:|------------------:|---------------------------:|----------------------:|
| tyre_radius x0.94 |        0.937 |           0.942 |          0.932 |           117.492 |             0.551 |                      0.626 |                 0.431 |
| tyre_radius x0.97 |        0.912 |           0.925 |          0.898 |            54.965 |             0.699 |                      0.688 |                 0.583 |
| tyre_radius x1.03 |        0.887 |           0.917 |          0.856 |            41.588 |             0.724 |                      0.730 |                 0.644 |
| tyre_radius x1.06 |        0.929 |           0.942 |          0.915 |            98.007 |             0.604 |                      0.651 |                 0.442 |
| final_drive x0.98 |        0.853 |           0.908 |          0.797 |            21.230 |             0.808 |                      0.786 |                 0.740 |
| final_drive x1.02 |        0.870 |           0.908 |          0.831 |            15.704 |             0.782 |                      0.734 |                 0.690 |
