"""Typed configuration loading (pydantic) for all YAML files in configs/."""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
from typing import Any

import yaml
from pydantic import BaseModel, ConfigDict

REPO_ROOT = Path(__file__).resolve().parents[3]
CONFIG_DIR = REPO_ROOT / "configs"


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class VehicleParams(_Strict):
    mass_kg: float
    wheelbase_m: float
    track_front_m: float
    track_rear_m: float
    tyre_radius_m: float
    gear_ratios: list[float]
    final_drive: float
    idle_rpm: float
    redline_rpm: float
    steering_ratio: float
    understeer_gradient: float
    drag_area_m2: float
    air_density: float
    rolling_resistance: float
    peak_torque_nm: float
    driveline_efficiency: float
    brake_gain: float
    friction_mu: float
    yaw_time_constant_s: float
    front_weight_fraction: float
    brake_front_fraction: float
    long_slip_stiffness: float
    max_lateral_g: float
    max_road_wheel_angle_rad: float


class SensorSpec(BaseModel):
    noise: float
    bias: float
    vibration: float = 0.0
    lowpass_hz: float | None = None


class SensorParams(_Strict):
    whl_spd: SensorSpec
    eng_rpm: SensorSpec
    throttle_pct: SensorSpec
    brake_press: SensorSpec
    steer_angle: SensorSpec
    accel_x: SensorSpec
    yaw_rate: SensorSpec
    whl_spd_min_kph: float


class DriverParams(_Strict):
    kp: float
    ki: float
    throttle_rate_pct_s: float
    brake_rate_bar_s: float
    steer_rate_deg_s: float
    upshift_rpm: dict[str, float]
    downshift_rpm: float
    min_shift_interval_s: float
    shift_duration_s: tuple[float, float]
    launch_slip_rpm: tuple[float, float]
    neutral_after_stop_s: float
    clutch_in_below_mps: float


class SimParams(_Strict):
    dt: float


class VehicleConfig(_Strict):
    vehicle: VehicleParams
    sensors: SensorParams
    driver: DriverParams
    sim: SimParams


def load_yaml(name_or_path: str | Path) -> dict[str, Any]:
    p = Path(name_or_path)
    if not p.suffix:
        p = CONFIG_DIR / f"{p}.yaml"
    elif not p.is_absolute() and not p.exists():
        p = CONFIG_DIR / p
    with open(p, encoding="utf-8") as f:
        return yaml.safe_load(f)


def load_vehicle_config(path: str | Path = "vehicle_hatchback") -> VehicleConfig:
    return VehicleConfig.model_validate(load_yaml(path))


def default_workers(workers: int | None = None) -> int:
    """Cap pool size: each worker imports numpy/scipy/sklearn (~0.5 GB); 16 GB machines ran out with 24."""
    return workers or max(1, min(8, (os.cpu_count() or 2) - 1))


def config_hash(obj: Any) -> str:
    if isinstance(obj, BaseModel):
        obj = obj.model_dump()
    s = json.dumps(obj, sort_keys=True, default=str)
    return hashlib.sha256(s.encode()).hexdigest()[:12]
