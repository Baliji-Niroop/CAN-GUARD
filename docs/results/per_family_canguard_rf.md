> SIMULATED DATA: all results come from a vehicle simulator, not a real car.

## Per-family breakdown: CAN-Guard RF



|                               |   recall |   ttd |   class_acc_all |   n |   culprit_top1 |   culprit_top3 |   culprit_set |
|:------------------------------|---------:|------:|----------------:|----:|---------------:|---------------:|--------------:|
| ('attack', 'constant_offset') |    1.000 | 0.086 |           0.900 |  10 |          0.800 |          0.800 |         0.800 |
| ('attack', 'fixed_value')     |    1.000 | 0.032 |           1.000 |   8 |          0.875 |          0.875 |         1.000 |
| ('attack', 'replay')          |    1.000 | 0.052 |           1.000 |   8 |          0.875 |          0.875 |         0.875 |
| ('attack', 'step')            |    1.000 | 0.073 |           1.000 |   8 |          0.750 |          0.875 |         0.750 |
| ('fault', 'drift')            |    0.889 | 7.225 |           0.667 |   9 |          0.875 |          1.000 |         1.000 |
| ('fault', 'dropout')          |    0.875 | 0.109 |           0.750 |   8 |          0.429 |          0.857 |         0.857 |
| ('fault', 'noise_increase')   |    0.800 | 5.397 |           0.600 |  10 |          0.625 |          1.000 |         1.000 |
| ('fault', 'stuck_at')         |    0.600 | 6.480 |           0.400 |  10 |          1.000 |          1.000 |         1.000 |
