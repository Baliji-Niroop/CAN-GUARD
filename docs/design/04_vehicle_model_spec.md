<!-- nav -->
[Docs index](../README.md) · [← 03_architecture](03_architecture.md) · [05_threat_and_fault_model →](05_threat_and_fault_model.md)

# 04 — Vehicle model specification

All values are **assumptions** for a *generic* Indian 5-speed manual front-wheel-drive hatchback; none describes a
specific commercial model. They live in `configs/vehicle_hatchback.yaml` (see D-010).

## 1. Parameters

| Symbol | Name | Default | Unit |
|---|---|---|---|
| m | kerb mass (+ payload 0–300) | 1000 | kg |
| L | wheelbase | 2.45 | m |
| t_f, t_r | front / rear track | 1.50 / 1.50 | m |
| r | effective rolling radius (185/65 R15) | 0.305 | m |
| i_1..i_5 | gear ratios | 3.55, 1.95, 1.30, 0.95, 0.76 | – |
| i_f | final drive | 4.45 | – |
| n_idle, n_max | idle / redline | 850 / 6000 | rpm |
| i_s | steering ratio (hand wheel : road wheel) | 15 | – |
| K_us | understeer gradient | 0.04 | rad per g (dimensionless) |
| C_d·A | drag area | 0.67 | m² |
| ρ | air density | 1.2 | kg/m³ |
| C_rr | rolling resistance coefficient | 0.012 | – |
| T_max | peak engine torque (flat 2500–4500 rpm, tapered outside) | 113 | N·m |
| η | driveline efficiency | 0.90 | – |
| k_b | brake decel per bar of master-cylinder pressure | 0.10 | (m/s²)/bar |
| μ | tyre–road friction (dry) | 0.9 | – |
| τ_ψ | yaw response time constant | 0.15 | s |

Tyre check: sidewall 0.65·185 = 120 mm, rim 15″ = 381 mm → unloaded diameter 621 mm, static radius 0.311 m;
effective rolling radius ≈ 0.305 m (≈2 % deflection), consistent with the default.

## 2. Coordinate and sign conventions (defined once)
- x forward, y left, z up (ISO 8855). **Positive yaw rate ψ̇ = left turn (counter-clockwise from above).**
- Positive steering-wheel angle = turn left.
- Reference speed **v** is the forward speed of the **rear-axle centre** (non-driven axle, no slip angle assumed).
- Speeds in the model are m/s; on CAN wheel speeds are km/h, yaw rate deg/s, steering deg.

## 3. Relations

### 3.1 Engine to wheel (clutch engaged, no slip)
Wheel angular speed ω_w = v_d / r, where v_d is the driven (front) axle mean speed. Through the gearbox and final drive
ω_e = ω_w · i_g · i_f. With ω_e = 2π·n/60 (n in rpm):

  **v_d = (2π · n / 60) · r / (i_g · i_f)**  [m/s]  ⇔  **n_pred = 60 · v_d · i_g · i_f / (2π r)** [rpm].

Example: 5th gear, 100 km/h (27.78 m/s): n = 60·27.78·0.76·4.45/(2π·0.305) ≈ 2940 rpm.
- **Clutch slip** (launch and shift): engine speed is decoupled; n ≥ n_pred during launch (slipping clutch held at
  ~1400–2000 rpm until lock-up), and n moves toward the new gear's n_pred over the shift duration.
- **Neutral / clutch pressed** (`gear = 0` or `clutch_sw = 1`): no relation; n relaxes toward idle (first order, τ≈0.6 s).
- The detector masks the engine-to-wheel check when `gear == 0`, `clutch_sw == 1`, or for 0.8 s after either
  ends, and in the launch zone gear ≤ 1 & v_d < 4.5 m/s (D-019).

### 3.2 Longitudinal dynamics
Force balance at the driven wheels:

  m·a = F_tr − F_brake − ½ρC_dA·v² − C_rr·m·g − m·g·sin θ

with F_tr = η · T_e(n, throttle) · i_g · i_f / r (zero when clutch open), F_brake = m·k_b·p_brake, and grade θ = 0
by default (see D-011). The resulting a is clipped to ±μ·g. Speed integrates with dt = 0.01 s (explicit Euler is
adequate at this step; a test checks energy/velocity consistency for a constant-force case).

The **IMU longitudinal acceleration** reports a_x = a + g·sin θ + noise, filtered by the sensor's internal 2nd-order
low-pass (cut-off 10 Hz). The detector compares a_x with the derivative of the reference speed, using the same
low-pass on both so phase lag cancels:

  r_acc = LP(a_x) − LP(d v_ref / dt).

The **driver model** is a PI controller on target speed producing a demand; positive demand → throttle %, negative →
brake pressure (bar), with a dead-band and pedal rate limits.

### 3.3 Wheel speeds in a turn (rigid body, zero slip angle)
For yaw rate ψ̇ and rear-axle-centre speed v:
- rear: **v_RL = v − ψ̇·t_r/2**, **v_RR = v + ψ̇·t_r/2**;
- front wheel centres move with velocity (v ∓ ψ̇·t_f/2, L·ψ̇), so (wheels are steered along their velocity)
  **v_FL = √((v − ψ̇ t_f/2)² + (Lψ̇)²)**, **v_FR = √((v + ψ̇ t_f/2)² + (Lψ̇)²)**.
Hence v_R − v_L = ψ̇·t on each axle (to first order on the front), and the front axle is slightly faster than the rear
in a turn. Each wheel additionally has small random longitudinal slip (σ = 0.2 %) and the driven wheels have
traction slip s ≈ F_tr/(C_x·F_z) with C_x = 12 (≈1 % at 1000 N).

### 3.4 Steering to yaw (steady state)
δ = steering_wheel_angle / i_s. Steady-state bicycle model with understeer gradient:

  **ψ̇_ss = v·δ / (L + K_us·v²/g)**.

Derivation: δ = L/R + K_us·a_y/g, with R = v/ψ̇ and a_y = v·ψ̇ → δ = ψ̇·(L/v + K_us·v/g). The model applies a
first-order lag ψ̇' = (ψ̇_ss − ψ̇)/τ_ψ and limits |a_y| = |v·ψ̇| ≤ 0.8·μ·g. The driver model generates *desired* yaw
rate from the path (turn, roundabout, lane change) and inverts the formula for the steering angle.

### 3.5 Gear selection
Up-shift when n > n_up(style) (city 2300, arterial 2500, highway 2700 rpm), down-shift when n < 1300 rpm or on
strong deceleration; ≥1.5 s between shifts (hysteresis). A shift lasts 0.4–0.9 s (random): clutch pressed,
`gear` reports 0 (neutral) for the middle portion, engine speed falls toward the new gear's n_pred.
At standstill the driver selects neutral with the clutch released after ≥3 s; launches start in 1st with clutch slip.

### 3.6 Benign disturbances (part of the world, must not raise attack alarms)
| Name | Effect in the model |
|---|---|
| `tyre_radius_change` | true radius ×(1 ± 3–6 %) for the whole run or from a time point (inflation / tyre swap); detector keeps nominal r |
| `payload_change` | m += 0–300 kg (changes acceleration response only) |
| `abs_braking` | hard-braking events; wheel speeds dip 5–25 % below vehicle speed in 5–10 Hz cycles while pressure modulates |
| `clutch_slip` | longer / harsher launch slips and slow shifts (rpm far above n_pred for 1–3 s) |
| `speed_bump` | vertical disturbance → a_x spike ±1–2 m/s² for ~0.3 s, brief wheel-speed ripple, speed reduction before |
| `low_mu_spin` | μ drops to 0.3 for 2–6 s; driven wheels spin up 10–30 % above rear wheels under throttle |
| `frame_loss` | natural loss bursts: 1–5 consecutive frames of one message dropped |

## 4. Driving cycles
Generated from seeds as sequences of segments (accelerate / cruise / decelerate / stop / creep), with path events
(turn, roundabout, lane change, overtake).

| Cycle id | Description | Speed range | Stops | Path events |
|---|---|---|---|---|
| `city_stop_go` | Indian city stop-and-go, short stops, creeping at 3–10 km/h | 0–45 km/h | frequent (every 15–60 s) | turns, roundabouts |
| `arterial` | moderate speeds, signals, lane changes | 20–70 km/h | occasional | lane changes, turns |
| `highway` | cruise with overtakes | 60–110 km/h | rare | lane changes, overtakes |
| `wltc_like` | constructed low/medium/high/extra-high phases resembling the *shape* of WLTC; **not** official WLTC data | 0–120 km/h | per phase | mild turns |

Durations 120–600 s (dataset default 120–300 s).

## 5. Signals, units, sensor model

| Signal | Unit | Truth source | Noise σ | Bias (per run) | Quantisation (CAN) |
|---|---|---|---|---|---|
| `whl_spd_fl/fr/rl/rr` | km/h | §3.3 | 0.10 | ±0.05 | 0.0625 |
| `eng_rpm` | rpm | §3.1 / clutch model | 10 | ±5 | 0.25 |
| `gear` | – (0=N,1–5) | §3.5 | – | – | 1 |
| `clutch_sw` | – (0/1) | §3.5 | – | – | 1 |
| `throttle_pct` | % | driver model | 0.2 | ±0.2 | 0.1 |
| `brake_press` | bar | driver model | 0.2 | ±0.1 | 0.05 |
| `steer_angle` | deg (hand wheel) | §3.4 inverse | 0.2 | ±0.3 | 0.1 |
| `accel_x` | m/s² | §3.2 | 0.02 (+ vibration 0.03) | ±0.02 | 0.001 |
| `yaw_rate` | deg/s | §3.4 | 0.05 | ±0.05 | 0.01 |

Noise values are assumptions (D-012). `clutch_sw` is not in the master prompt's signal list; it is added because
the prompt requires explicit treatment of clutch-pressed states (D-013).

## 6. CAN mapping (summary; full layout in `configs/can_messages.yaml` and generated `can_messages.dbc`)

| ID | Message | Period | Signals (bits, factor) |
|---|---|---|---|
| 0x0A0 | `WheelSpeeds` | 10 ms | 4 × 12 bit, 0.0625 km/h |
| 0x0C0 | `EngineData` | 10 ms | `eng_rpm` 16 bit 0.25 rpm; `gear` 4 bit; `clutch_sw` 1 bit |
| 0x110 | `Pedals` | 20 ms | `throttle_pct` 10 bit 0.1 %; `brake_press` 12 bit 0.05 bar |
| 0x120 | `Steering` | 10 ms | `steer_angle` signed 16 bit 0.1 deg |
| 0x130 | `Dynamics` | 20 ms | `accel_x` signed 16 bit 0.001 m/s²; `yaw_rate` signed 16 bit 0.01 deg/s |

Every message: rolling counter 4 bit (byte 6 low nibble), CRC-8 in byte 7 (see `06`).

## 7. Analytical sanity cases (tested)
1. Constant speed, straight line: all four wheel speeds equal v, a_x = 0, ψ̇ = 0, n = n_pred(v, gear).
2. Steady-state circle radius R at speed v: ψ̇ = v/R; v_RR − v_RL = ψ̇·t_r; δ = L/R + K_us·v²/(gR).
3. Engine-to-wheel: 5th gear at 100 km/h gives n ≈ 2940 rpm.
