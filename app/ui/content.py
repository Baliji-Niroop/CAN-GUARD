"""Static explanatory content shown in the dashboard (single source of plain-language wording)."""

from __future__ import annotations

# --- verdicts: label, icon, colour (status palette; always shown with icon + label), meaning, action ---
VERDICTS = {
    "attack": {
        "label": "Attack", "icon": "gpp_maybe", "color": "#991B1B", "tint": "#FFEDEA",
        "meaning": "The value is being lied about: someone is sending fake data on the bus.",
        "action": "Treat as a security incident: log it, alert, and stop trusting this signal for safety functions.",
    },
    "fault": {
        "label": "Sensor fault", "icon": "build", "color": "#B45309", "tint": "#FEF3C7",
        "meaning": "The sensor or its wiring is broken; the value is wrong but nobody is attacking.",
        "action": "Workshop visit: check the sensor, connector and wiring named below.",
    },
    "benign_disturbance": {
        "label": "Benign driving effect", "icon": "verified_user", "color": "#006A63", "tint": "#E6F7F5",
        "meaning": "Physics really changed (hard braking, wheel spin, speed bump, tyre change). Not a problem.",
        "action": "No action. Informational only.",
    },
    "normal": {
        "label": "Noise", "icon": "graphic_eq", "color": "#475569", "tint": "#F1F5F9",
        "meaning": "A small blip that most likely is just measurement noise.",
        "action": "No action.",
    },
}
TRUTH_LABEL = {"attack": "attack", "fault": "fault", "benign": "benign_disturbance"}

# --- physics checks in plain words ---
CHECKS_INFO = {
    "wheel_front_lr": ("Front wheels: left vs right",
                       "In a turn the outer wheel spins faster. The difference must match the turning (yaw) rate.",
                       "front-left / front-right wheel speed, yaw rate"),
    "wheel_rear_lr": ("Rear wheels: left vs right",
                      "Same idea on the rear axle: left/right difference = yaw rate × track width.",
                      "rear-left / rear-right wheel speed, yaw rate"),
    "wheel_axle": ("Front axle vs rear axle",
                   "Front and rear wheels must travel at almost the same speed (small, predictable tyre slip).",
                   "all four wheel speeds, yaw rate, acceleration"),
    "engine_wheel": ("Engine RPM vs wheel speed",
                     "With the clutch engaged, RPM = wheel speed × gear ratio. Skipped while shifting or launching.",
                     "engine RPM, gear, clutch, front wheel speeds"),
    "speed_accel": ("Accelerometer vs change in speed",
                    "The accelerometer must agree with how fast the wheel speed is changing.",
                    "acceleration sensor, rear wheel speeds"),
    "steer_yaw": ("Steering vs turning rate",
                  "Turning the steering wheel at a given speed produces a predictable yaw rate.",
                  "steering angle, yaw rate, speed"),
    "pedal_accel": ("Pedals vs actual acceleration",
                    "Throttle and brake should produce the acceleration a force model predicts.",
                    "throttle, brake pressure, gear, RPM, acceleration"),
}

SIGNALS_INFO = {
    "whl_spd_fl": ("Front-left wheel speed", "km/h"), "whl_spd_fr": ("Front-right wheel speed", "km/h"),
    "whl_spd_rl": ("Rear-left wheel speed", "km/h"), "whl_spd_rr": ("Rear-right wheel speed", "km/h"),
    "eng_rpm": ("Engine speed", "rpm"), "gear": ("Gear position", "0 = neutral"),
    "clutch_sw": ("Clutch pedal pressed", "0/1"), "throttle_pct": ("Throttle position", "%"),
    "brake_press": ("Brake pressure", "bar"), "steer_angle": ("Steering-wheel angle", "deg"),
    "accel_x": ("Longitudinal acceleration", "m/s²"), "yaw_rate": ("Yaw (turning) rate", "deg/s"),
}

# signals that make sense together on one chart (same unit)
SIGNAL_GROUPS = {
    "whl_spd_fl": ["whl_spd_fl", "whl_spd_fr", "whl_spd_rl"], "whl_spd_fr": ["whl_spd_fr", "whl_spd_fl", "whl_spd_rr"],
    "whl_spd_rl": ["whl_spd_rl", "whl_spd_rr", "whl_spd_fl"], "whl_spd_rr": ["whl_spd_rr", "whl_spd_rl", "whl_spd_fr"],
}

FAMILY_INFO = {
    "fixed_value": "attack: value pinned to a constant (e.g. speed = 0)",
    "constant_offset": "attack: a moderate constant offset added to the true value",
    "step": "attack: a large sudden jump",
    "replay": "attack: an earlier recording of the message is played back",
    "stuck_at": "fault: sensor frozen at its last value",
    "dropout": "fault: sensor drops to zero / frames go missing",
    "noise_increase": "fault: sensor becomes very noisy",
    "drift": "fault: slow calibration drift",
}
