> SIMULATED DATA: all results come from a vehicle simulator, not a real car.

## Held-out families (ramp, replay, drift) — models retrained without them

CAN-Guard detection is unsupervised (calibrated on normal data) so its recall does not depend on training families; classification and the ML-only detector do.

|                           |      n |   recall |   class_acc |
|:--------------------------|-------:|---------:|------------:|
| ('canguard_rf', 'drift')  | 15.000 |    0.800 |       0.533 |
| ('canguard_rf', 'ramp')   | 15.000 |    0.667 |       0.000 |
| ('canguard_rf', 'replay') | 17.000 |    0.824 |       0.706 |
| ('canguard_dt', 'drift')  | 15.000 |    0.800 |       0.533 |
| ('canguard_dt', 'ramp')   | 15.000 |    0.667 |       0.067 |
| ('canguard_dt', 'replay') | 17.000 |    0.824 |       0.647 |
| ('ml_only', 'drift')      | 15.000 |    0.800 |       0.400 |
| ('ml_only', 'ramp')       | 15.000 |    0.533 |       0.267 |
| ('ml_only', 'replay')     | 17.000 |    0.765 |       0.294 |
