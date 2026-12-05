> SIMULATED DATA: all results come from a vehicle simulator, not a real car.

## Detection recall per family, all systems



|                             |   timing_only |   physics_only |   canguard_dt |   canguard_rf |   ml_only |
|:----------------------------|--------------:|---------------:|--------------:|--------------:|----------:|
| ('attack', 'coordinated')   |         0.000 |          1.000 |         1.000 |         1.000 |     0.000 |
| ('attack', 'ramp')          |         0.000 |          1.000 |         1.000 |         1.000 |     1.000 |
| ('attack', 'step')          |         1.000 |          1.000 |         1.000 |         1.000 |     0.000 |
| ('fault', 'dropout')        |         0.000 |          1.000 |         1.000 |         1.000 |     1.000 |
| ('fault', 'noise_increase') |         0.000 |          1.000 |         1.000 |         1.000 |     1.000 |
| ('fault', 'scale_error')    |         0.000 |          0.000 |         0.000 |         0.000 |     0.000 |
