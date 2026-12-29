"""Runs the steps in order: burst, median, health check, depth."""

from dataclasses import dataclass

from sump.depth import column_to_depth, ma_to_column, raw_to_volts, volts_to_ma
from sump.health import Fault, check
from sump.median import median


@dataclass(frozen=True)
class Reading:
    raw: int | None
    volts: float | None
    ma: float | None
    depth_cm: float | None  # always None when there is a fault
    fault: Fault | None


def take_reading(sensor, settings):
    return from_burst([sensor.read_raw() for _ in range(settings.burst_size)], settings)


def from_burst(burst, settings):
    """`burst` holds raw counts, with None for each reading that failed."""
    valid = [raw for raw in burst if raw is not None]
    raw = volts = ma = depth_cm = None
    if valid:
        raw = median(valid)
        volts = raw_to_volts(raw)
        ma = volts_to_ma(volts, settings.resistor_ohm)
    fault = check(len(valid), len(burst), raw, ma, settings.low_ma, settings.high_ma)
    if fault is None:
        depth_cm = column_to_depth(ma_to_column(ma), settings.slope, settings.zero_cm,
                                   settings.probe_offset_cm)
    return Reading(raw, volts, ma, depth_cm, fault)
