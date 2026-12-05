> SIMULATED DATA: all results come from a vehicle simulator, not a real car.

## Held-out families (ramp, replay, drift) — models retrained without them

CAN-Guard detection is unsupervised (calibrated on normal data) so its recall does not depend on training families; classification and the ML-only detector do.

|                         |     n |   recall |   class_acc |
|:------------------------|------:|---------:|------------:|
| ('canguard_rf', 'ramp') | 1.000 |    1.000 |       0.000 |
| ('canguard_dt', 'ramp') | 1.000 |    1.000 |       0.000 |
| ('ml_only', 'ramp')     | 1.000 |    0.000 |       0.000 |
