> SIMULATED DATA: all results come from a vehicle simulator, not a real car.

## Failure gallery (worst 10 mistakes)

Plots: docs/results/failures/*.png

|   rank | error                | run_id           | family         | level   | targets      |   duration_s | plot                    | note                                                                                    |
|-------:|:---------------------|:-----------------|:---------------|:--------|:-------------|-------------:|:------------------------|:----------------------------------------------------------------------------------------|
|      0 | attack called fault  | quick_test_00011 | step           | A1      | accel_x      |       44.800 | failures/failure_00.png | checks=wheel_axle|speed_accel|pedal_accel; flatness=0.00; onset=0.84; noise_ratio=15.86 |
|      1 | fault called attack  | quick_test_00003 | dropout        |         | throttle_pct |       59.700 | failures/failure_01.png | checks=pedal_accel; flatness=0.00; onset=1.00; noise_ratio=32.48                        |
|      2 | benign called attack | quick_test_00005 | payload_change |         |              |      142.500 | failures/failure_02.png | checks=pedal_accel; flatness=0.22; onset=0.12; noise_ratio=0.57                         |
