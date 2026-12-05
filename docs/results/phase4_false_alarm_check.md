# Phase 4 false-alarm check (SIMULATED DATA)

Validation normal runs: 60 x 240 s (4.00 h), seeds 20000+.
Dev-holdout normal runs: 60 x 240 s (4.00 h), seeds 50000+.
Budget: 1.0 event/h. CV-selected margin: 1.75.

| check | threshold |
|---|---|
| wheel_front_lr | 61.9 |
| wheel_rear_lr | 112.6 |
| wheel_axle | 430.6 |
| engine_wheel | 2.0 |
| speed_accel | 260.5 |
| steer_yaw | 2312.9 |
| pedal_accel | 560.8 |

**Dev-holdout false events: 0 in 4.00 h = 0.00 /h (within budget).** Physics checks only (timing checks need frames).

| cycle | seed | onset [s] | checks |
|---|---|---|---|
