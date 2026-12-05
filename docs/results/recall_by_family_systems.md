> SIMULATED DATA: all results come from a vehicle simulator, not a real car.

## Detection recall per family, all systems



|                                  |   timing_only |   physics_only |   canguard_dt |   canguard_rf |   ml_only |
|:---------------------------------|--------------:|---------------:|--------------:|--------------:|----------:|
| ('attack', 'constant_offset')    |         0.467 |          0.867 |         0.867 |         0.867 |     0.467 |
| ('attack', 'coordinated')        |         0.000 |          1.000 |         1.000 |         1.000 |     1.000 |
| ('attack', 'fixed_value')        |         0.357 |          1.000 |         1.000 |         1.000 |     0.929 |
| ('attack', 'flooding')           |         1.000 |          1.000 |         1.000 |         1.000 |     0.000 |
| ('attack', 'ramp')               |         0.000 |          0.667 |         0.667 |         0.667 |     0.533 |
| ('attack', 'replay')             |         0.471 |          0.824 |         0.824 |         0.824 |     0.706 |
| ('attack', 'step')               |         0.600 |          0.933 |         0.933 |         0.933 |     0.733 |
| ('attack', 'suspension')         |         1.000 |          1.000 |         1.000 |         1.000 |     1.000 |
| ('fault', 'drift')               |         0.000 |          0.800 |         0.800 |         0.800 |     0.733 |
| ('fault', 'dropout')             |         0.312 |          0.938 |         0.938 |         0.938 |     1.000 |
| ('fault', 'gain_offset')         |         0.000 |          0.933 |         0.933 |         0.933 |     0.467 |
| ('fault', 'intermittent_spikes') |         0.000 |          1.000 |         1.000 |         1.000 |     0.846 |
| ('fault', 'noise_increase')      |         0.000 |          0.357 |         0.357 |         0.357 |     0.500 |
| ('fault', 'saturation')          |         0.000 |          0.929 |         0.929 |         0.929 |     1.000 |
| ('fault', 'scale_error')         |         0.000 |          0.688 |         0.688 |         0.688 |     0.062 |
| ('fault', 'stuck_at')            |         0.000 |          0.733 |         0.733 |         0.733 |     0.933 |
