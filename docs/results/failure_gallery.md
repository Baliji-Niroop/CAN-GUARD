> SIMULATED DATA: all results come from a vehicle simulator, not a real car.

## Failure gallery (worst 10 mistakes)

Plots: docs/results/failures/*.png

|   rank | error                | run_id          | family          | level   | targets                |   duration_s | plot                    | note                                                                                           |
|-------:|:---------------------|:----------------|:----------------|:--------|:-----------------------|-------------:|:------------------------|:-----------------------------------------------------------------------------------------------|
|      0 | missed attack        | full_test_00100 | replay          | A2      | eng_rpm|gear|clutch_sw |       57.200 | failures/failure_00.png | replayed values were physically plausible for the current driving state                        |
|      1 | missed attack        | full_test_00320 | replay          | A1      | eng_rpm|gear|clutch_sw |       26.900 | failures/failure_01.png | replayed values were physically plausible for the current driving state                        |
|      2 | missed attack        | full_test_00359 | constant_offset | A2      | brake_press            |       15.100 | failures/failure_02.png | spoof magnitude/slope stayed within calibrated residual noise or was absorbed by bias tracking |
|      3 | attack called fault  | full_test_00138 | ramp            | A2      | brake_press            |       56.500 | failures/failure_03.png | checks=pedal_accel; flatness=0.11; onset=0.05; noise_ratio=0.60                                |
|      4 | attack called fault  | full_test_00130 | ramp            | A2      | yaw_rate               |       46.200 | failures/failure_04.png | checks=wheel_front_lr|wheel_rear_lr|steer_yaw; flatness=0.04; onset=0.01; noise_ratio=8.78     |
|      5 | attack called fault  | full_test_00266 | ramp            | A2      | whl_spd_fr             |       39.700 | failures/failure_05.png | checks=wheel_front_lr|wheel_axle|engine_wheel; flatness=0.17; onset=0.03; noise_ratio=1.95     |
|      6 | fault called attack  | full_test_00116 | stuck_at        |         | throttle_pct           |       54.500 | failures/failure_06.png | checks=pedal_accel; flatness=0.46; onset=0.03; noise_ratio=0.63                                |
|      7 | fault called attack  | full_test_00308 | saturation      |         | eng_rpm                |       53.700 | failures/failure_07.png | checks=engine_wheel|pedal_accel; flatness=1.00; onset=1.01; noise_ratio=2.41                   |
|      8 | fault called attack  | full_test_00115 | gain_offset     |         | eng_rpm                |       52.100 | failures/failure_08.png | checks=engine_wheel|pedal_accel; flatness=1.00; onset=0.08; noise_ratio=1.73                   |
|      9 | benign called attack | full_test_00300 | low_mu_spin     |         |                        |        4.800 | failures/failure_09.png | checks=wheel_front_lr|wheel_axle; flatness=0.18; onset=0.98; noise_ratio=3.91                  |
