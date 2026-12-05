> SIMULATED DATA: all results come from a vehicle simulator, not a real car.

## Stealth (A3) analysis

Same test runs and fake trajectories; A3+ additionally models tyre slip and spoofs throttle/brake with the exact inverse of the detector's nominal pedal model. Only the steering stays genuine, and the fake yaw is derived from it.

| variant                          |   n |   recall |   classified_attack |   ttd_median_s | checks_firing                                                             |
|:---------------------------------|----:|---------:|--------------------:|---------------:|:--------------------------------------------------------------------------|
| A3                               |  14 |    1.000 |               0.857 |          0.346 | pedal_accel:23, wheel_axle:11, engine_wheel:8, speed_accel:6, steer_yaw:1 |
| A3+ (slip-aware, pedals spoofed) |  14 |    1.000 |               0.429 |          1.719 | pedal_accel:12, engine_wheel:7, speed_accel:7, steer_yaw:1, wheel_axle:1  |
