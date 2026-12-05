"""Vectorised encoder / decoder (numpy bit packing, Intel byte order) + illustrative CRC-8 and counters.

Bit-exact with `cantools` for the generated DBC (tested). CRC-8 SAE J1850: poly 0x1D, init 0xFF, xor-out 0xFF,
over [id & 0xFF, id >> 8, data[0..6]]. This is NOT AUTOSAR E2E/SecOC and provides no cryptographic protection.
"""

from __future__ import annotations

from functools import lru_cache

import numpy as np

from canguard.can_layer.messages import CanConfig, MessageDef


@lru_cache(maxsize=8)
def crc8_table(poly: int) -> np.ndarray:
    tbl = np.zeros(256, dtype=np.uint8)
    for b in range(256):
        c = b
        for _ in range(8):
            c = ((c << 1) ^ poly) & 0xFF if c & 0x80 else (c << 1) & 0xFF
        tbl[b] = c
    return tbl


def crc8(data7: np.ndarray, can_id: int, cfg: CanConfig) -> np.ndarray:
    """data7: (N, 7) uint8 -> (N,) uint8."""
    tbl = crc8_table(cfg.crc.poly)
    n = data7.shape[0]
    c = np.full(n, cfg.crc.init, dtype=np.uint8)
    for byte in (can_id & 0xFF, (can_id >> 8) & 0xFF):
        c = tbl[c ^ np.uint8(byte)]
    for k in range(7):
        c = tbl[c ^ data7[:, k]]
    return c ^ np.uint8(cfg.crc.xor_out)


def crc8_scalar(data7: bytes, can_id: int, cfg: CanConfig) -> int:
    return int(crc8(np.frombuffer(bytes(data7), dtype=np.uint8).reshape(1, 7), can_id, cfg)[0])


def _to_raw(x: np.ndarray, s) -> np.ndarray:
    raw = np.round((np.asarray(x, dtype=float) - s.offset) / s.factor)
    if s.signed:
        lo, hi = -(1 << (s.length - 1)), (1 << (s.length - 1)) - 1
    else:
        lo, hi = 0, (1 << s.length) - 1
    raw = np.clip(np.nan_to_num(raw, nan=0.0), lo, hi).astype(np.int64)
    return raw & ((1 << s.length) - 1)


def encode(msg: MessageDef, values: dict[str, np.ndarray], counter: np.ndarray, cfg: CanConfig,
           crc_override: np.ndarray | None = None) -> np.ndarray:
    """Return (N, 8) uint8 payloads. crc_override: per-row CRC value, or -1 to compute the correct CRC."""
    n = len(counter)
    word = np.zeros(n, dtype=np.uint64)
    for s in msg.signals:
        word |= _to_raw(values[s.name], s).astype(np.uint64) << np.uint64(s.start)
    cnt = (np.asarray(counter, dtype=np.int64) & ((1 << cfg.counter.length) - 1)).astype(np.uint64)
    word |= cnt << np.uint64(cfg.counter.start)
    data = word.astype("<u8").view(np.uint8).reshape(n, 8).copy()
    crc = crc8(data[:, :7], msg.id, cfg)
    if crc_override is not None:
        ov = np.asarray(crc_override)
        crc = np.where(ov >= 0, ov, crc).astype(np.uint8)
    data[:, 7] = crc
    return data


def decode(msg: MessageDef, data: np.ndarray, cfg: CanConfig) -> dict[str, np.ndarray]:
    """(N, 8) uint8 -> physical values + 'counter' + 'crc_ok'."""
    data = np.ascontiguousarray(data, dtype=np.uint8)
    word = data.view("<u8").reshape(-1)
    out: dict[str, np.ndarray] = {}
    for s in msg.signals:
        raw = ((word >> np.uint64(s.start)) & np.uint64((1 << s.length) - 1)).astype(np.int64)
        if s.signed:
            raw = np.where(raw >= (1 << (s.length - 1)), raw - (1 << s.length), raw)
        out[s.name] = raw * s.factor + s.offset
    out["counter"] = ((word >> np.uint64(cfg.counter.start)) & np.uint64((1 << cfg.counter.length) - 1)).astype(
        np.int64
    )
    out["crc_ok"] = crc8(data[:, :7], msg.id, cfg) == data[:, 7]
    return out
