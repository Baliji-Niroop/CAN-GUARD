> SIMULATED DATA: all results come from a vehicle simulator, not a real car.

## Confusion matrix — CAN-Guard (random forest), events



|                         |   pred_normal |   pred_fault |   pred_attack |   pred_benign_disturbance |
|:------------------------|--------------:|-------------:|--------------:|--------------------------:|
| true_normal             |             7 |            1 |             0 |                         3 |
| true_fault              |             1 |           96 |            20 |                        17 |
| true_attack             |             0 |           30 |           106 |                         2 |
| true_benign_disturbance |             6 |            8 |             1 |                       244 |
