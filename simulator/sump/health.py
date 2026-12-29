"""Decides whether a reading is believable. A faulty reading must never become a depth."""

from enum import Enum

SATURATED_RAW = 32767


class Fault(Enum):
    ADC_MISSING = "ADC missing"
    SATURATED = "saturated"
    CURRENT_TOO_LOW = "current too low"
    CURRENT_TOO_HIGH = "current too high"


def check(valid_count, burst_size, raw, ma, low_ma, high_ma):
    """Return the first matching fault, or None if the reading is believable."""
    if valid_count <= burst_size // 2:
        return Fault.ADC_MISSING
    if raw >= SATURATED_RAW:
        return Fault.SATURATED
    if ma < low_ma:
        return Fault.CURRENT_TOO_LOW
    if ma > high_ma:
        return Fault.CURRENT_TOO_HIGH
    return None
