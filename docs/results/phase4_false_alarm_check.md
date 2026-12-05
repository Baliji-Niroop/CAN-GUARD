# Phase 4 false-alarm check (SIMULATED DATA)

Validation normal runs: 60 x 240 s (4.00 h), seeds 20000+.
Dev-holdout normal runs: 60 x 240 s (4.00 h), seeds 50000+.
Budget: 1.0 event/h. CV-selected margin: 2.0.

| check | threshold |
|---|---|
| wheel_front_lr | 63.7 |
| wheel_rear_lr | 101.7 |
| wheel_axle | 437.7 |
| engine_wheel | 5.1 |
| speed_accel | 305.2 |
| steer_yaw | 2401.8 |
| pedal_accel | 4671.5 |

**Dev-holdout false events: 1 in 4.00 h = 0.25 /h (within budget).** Physics checks only (timing checks need frames).

| cycle | seed | onset [s] | checks |
|---|---|---|---|
| highway | 50002 | 145.7 | wheel_front_lr |
