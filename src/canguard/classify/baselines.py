"""Baseline for comparison: a timing-only IDS that looks only at protocol anomalies (no physics)."""

from __future__ import annotations


def timing_only_class(feats: dict) -> str:
    """Protocol anomalies (bad CRC, bad counter) -> attack; anything else seen only as silence/loss -> fault."""
    if feats.get("crc_errors", 0) > 0 or feats.get("counter_errors", 0) > 0 or feats.get("rate_ratio_max", 1) > 1.5:
        return "attack"
    return "fault"
