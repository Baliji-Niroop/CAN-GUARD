> SIMULATED DATA: all results come from a vehicle simulator, not a real car.

## Stealth (A3) analysis

Same test runs and fake trajectories; A3+ additionally models tyre slip and spoofs throttle/brake with the exact inverse of the detector's nominal pedal model. Only the steering stays genuine, and the fake yaw is derived from it.

| variant                          |   n |   recall |   classified_attack |   ttd_median_s | checks_firing                               |
|:---------------------------------|----:|---------:|--------------------:|---------------:|:--------------------------------------------|
| A3                               |   1 |    1.000 |               1.000 |          0.246 | wheel_axle:1, engine_wheel:1, pedal_accel:1 |
| A3+ (slip-aware, pedals spoofed) |   1 |    1.000 |               1.000 |          0.246 | wheel_axle:1, engine_wheel:1, pedal_accel:1 |
