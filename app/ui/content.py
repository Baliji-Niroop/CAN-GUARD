"""Static explanatory content shown in the dashboard (single source of plain-language wording)."""

from __future__ import annotations

# --- verdicts: label, icon, colour (status palette; always shown with icon + label), meaning, action ---
VERDICTS = {
    "attack": {
        "label": "Attack suspected", "icon": "", "color": "#ef6b6b", "tint": "rgba(239,107,107,.12)",
        "meaning": "The value is being lied about: someone is sending fake data on the bus.",
        "action": "Treat as a security incident: log it, alert, and stop trusting this signal for safety functions.",
    },
    "fault": {
        "label": "Sensor fault", "icon": "", "color": "#e0a458", "tint": "rgba(224,164,88,.12)",
        "meaning": "The sensor or its wiring is broken; the value is wrong but nobody is attacking.",
        "action": "Workshop visit: check the sensor, connector and wiring named below.",
    },
    "benign_disturbance": {
        "label": "Benign driving effect", "icon": "", "color": "#5fbf8a", "tint": "rgba(95,191,138,.12)",
        "meaning": "Physics really changed (hard braking, wheel spin, speed bump, tyre change). Not a problem.",
        "action": "No action. Informational only.",
    },
    "normal": {
        "label": "Noise", "icon": "", "color": "#8b8f96", "tint": "rgba(139,143,150,.14)",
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

ATTACKER_LEVELS = {
    "A1": ("Naive injector", "Sends fake frames but doesn't know the counter/CRC/timing. Easy to catch from timing alone."),
    "A2": ("Protocol-aware", "Correct counters, CRC and timing; fakes one or a few signals. Only physics can catch it."),
    "A3": ("Physics-aware stealth", "Fakes several signals so they agree with each other. The hardest case."),
}

BENIGN_INFO = {
    "tyre_radius_change": ("Tyre size / pressure change", "All wheel speeds read 3–6 % off true speed.",
                           "Slow, consistent offset on every wheel; counters and timing normal."),
    "abs_braking": ("ABS emergency braking", "Wheel speeds dip and oscillate while the brake is hammered.",
                    "Happens together with very high brake pressure."),
    "speed_bump": ("Speed bump", "Short spike on the accelerometer and a ripple on the wheels.",
                   "Lasts well under a second; front then rear axle."),
    "low_mu_spin": ("Wheel spin on a slippery road", "Driven (front) wheels spin faster than the rear ones.",
                    "Only the front axle, only while accelerating."),
    "clutch_slip": ("Clutch slip on launch / shift", "Engine RPM higher than wheel speed × gear ratio.",
                    "Only around launches and gear changes."),
    "frame_loss": ("A few CAN frames lost", "One message misses 1–5 frames.",
                   "Counter jumps forward a little, no duplicates, no bad CRC."),
    "payload_change": ("Passengers / luggage added", "The car accelerates a bit less for the same throttle.",
                       "Small, whole-drive change in the pedal-vs-acceleration check only."),
}

FAMILY_INFO = {
    "fixed_value": "attack: value pinned to a constant (e.g. speed = 0)",
    "constant_offset": "attack: a moderate constant offset added to the true value",
    "ramp": "attack: value slowly drifts away from the truth",
    "step": "attack: a large sudden jump",
    "replay": "attack: an earlier recording of the message is played back",
    "flooding": "attack: extra frames flood one message ID",
    "suspension": "attack: a message is silenced",
    "coordinated": "attack (A3): several signals faked consistently",
    "stuck_at": "fault: sensor frozen at its last value",
    "dropout": "fault: sensor drops to zero / frames go missing",
    "noise_increase": "fault: sensor becomes very noisy",
    "drift": "fault: slow calibration drift",
    "intermittent_spikes": "fault: loose connector, random spikes",
    "scale_error": "fault: wrong gain (reads x % too high/low)",
    "saturation": "fault: short to supply/ground, stuck at min/max",
    "gain_offset": "fault: ageing sensor, gain and offset change",
}

GLOSSARY = {
    "CAN bus": "The shared network the car's computers (ECUs) use to exchange signals. It has no sender authentication.",
    "Frame / message": "One CAN packet: an ID plus up to 8 data bytes. One message carries several signals.",
    "Counter / CRC": "A rolling number and a checksum inside every frame. Broken counters or CRCs mean frames from a "
                     "second sender (illustrative scheme here, not real cryptography).",
    "Residual": "Measured value minus what physics predicts from the other signals. Near zero = consistent.",
    "σ (sigma)": "How many times larger than normal noise a residual is. Above ~3 is unusual; above 10 is clearly wrong.",
    "CUSUM": "A detector that adds up small persistent deviations, so a lasting problem is caught even if each sample "
             "looks only slightly off.",
    "Event": "A continuous stretch of time where at least one check or timing rule is in alarm.",
    "Culprit / suspect set": "The signal whose expected 'fingerprint' best explains which checks fired. When physics "
                             "cannot separate two signals, both are listed.",
    "Confidence": "The classifier's calibrated probability for its verdict (0–100 %).",
    "Ground truth": "What the simulator actually injected. Only available because the data is simulated.",
    "Split (train / val / test)": "Drives used to train the model, to tune it, and to measure it. 'Test' drives were "
                                  "never seen during training.",
}

PAGES_HELP = {
    "Investigate a drive": "Pick a recorded (simulated) drive, see what really happened, what CAN-Guard concluded, "
                           "and why.",
    "Live CAN stream": "Play a drive over a virtual CAN bus in real time, optionally inject an attack or fault, and "
                       "watch detections appear.",
    "Benign look-alikes": "Normal driving effects that change the physics (ABS, tyre change…) — check they are NOT "
                          "flagged as attacks.",
    "Results & limits": "How well it works on drives it never saw, compared with simpler methods, and where it fails.",
    "How it works": "The pipeline, the seven physics checks, the attacker levels and a glossary.",
}
