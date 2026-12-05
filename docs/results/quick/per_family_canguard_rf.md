> SIMULATED DATA: all results come from a vehicle simulator, not a real car.

## Per-family breakdown — CAN-Guard RF



|                             |   recall |     ttd |   class_acc_all |   n |   culprit_top1 |   culprit_top3 |   culprit_set |
|:----------------------------|---------:|--------:|----------------:|----:|---------------:|---------------:|--------------:|
| ('attack', 'coordinated')   |    1.000 |   0.246 |           1.000 |   1 |          1.000 |          1.000 |         1.000 |
| ('attack', 'ramp')          |    1.000 |  36.333 |           0.000 |   1 |          1.000 |          1.000 |         1.000 |
| ('attack', 'step')          |    1.000 |   0.008 |           0.000 |   1 |          1.000 |          1.000 |         1.000 |
| ('fault', 'dropout')        |    1.000 |   3.084 |           0.000 |   1 |          0.000 |          0.000 |         1.000 |
| ('fault', 'noise_increase') |    1.000 |  12.335 |           0.000 |   1 |          1.000 |          1.000 |         1.000 |
| ('fault', 'scale_error')    |    0.000 | nan     |           0.000 |   1 |        nan     |        nan     |       nan     |
