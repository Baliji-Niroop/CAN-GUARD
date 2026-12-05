"""Message configuration model and DBC generation (configs/can_messages.yaml -> can_messages.dbc)."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

import cantools
from cantools.database.can import Database, Message, Signal
from pydantic import BaseModel

from canguard.utils.config import CONFIG_DIR, load_yaml


class SignalDef(BaseModel):
    name: str
    start: int
    length: int
    factor: float
    offset: float = 0.0
    signed: bool = False
    min: float
    max: float
    unit: str = ""


class MessageDef(BaseModel):
    name: str
    id: int
    period_ms: float
    jitter_ms: float
    signals: list[SignalDef]

    @property
    def period_s(self) -> float:
        return self.period_ms / 1000.0


class FieldDef(BaseModel):
    start: int
    length: int


class CrcDef(FieldDef):
    poly: int
    init: int
    xor_out: int


class BusDef(BaseModel):
    bitrate: int
    latency_ms: tuple[float, float]
    natural_loss_prob: float


class CanConfig(BaseModel):
    bus: BusDef
    counter: FieldDef
    crc: CrcDef
    messages: list[MessageDef]

    def by_name(self, name: str) -> MessageDef:
        return next(m for m in self.messages if m.name == name)

    def by_id(self, can_id: int) -> MessageDef:
        return next(m for m in self.messages if m.id == can_id)

    def message_of_signal(self, signal: str) -> MessageDef:
        return next(m for m in self.messages if any(s.name == signal for s in m.signals))

    @property
    def signal_names(self) -> list[str]:
        return [s.name for m in self.messages for s in m.signals]


@lru_cache(maxsize=4)
def load_can_config(path: str = "can_messages") -> CanConfig:
    return CanConfig.model_validate(load_yaml(path))


def build_database(cfg: CanConfig) -> Database:
    msgs = []
    for m in cfg.messages:
        sigs = [
            Signal(
                name=s.name, start=s.start, length=s.length, byte_order="little_endian", is_signed=s.signed,
                conversion=cantools.database.conversion.BaseConversion.factory(scale=s.factor, offset=s.offset),
                minimum=s.min, maximum=s.max, unit=s.unit or None,
            )
            for s in m.signals
        ]
        sigs.append(Signal(name=f"{m.name}_counter", start=cfg.counter.start, length=cfg.counter.length,
                           byte_order="little_endian"))
        sigs.append(Signal(name=f"{m.name}_crc", start=cfg.crc.start, length=cfg.crc.length,
                           byte_order="little_endian"))
        msgs.append(Message(frame_id=m.id, name=m.name, length=8, signals=sigs, cycle_time=int(m.period_ms),
                            senders=["SIM_ECU"]))
    return Database(messages=msgs)


def write_dbc(cfg: CanConfig | None = None, path: Path | None = None) -> Path:
    cfg = cfg or load_can_config()
    path = path or CONFIG_DIR / "can_messages.dbc"
    db = build_database(cfg)
    path.write_text(db.as_dbc_string(), encoding="utf-8")
    return path
