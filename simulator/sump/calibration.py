"""Finds the slope and zero that correct the probe, from known water heights."""

from dataclasses import dataclass, replace

from sump.depth import ma_to_column, raw_to_volts, volts_to_ma
from sump.reading import take_reading
from sump.settings import LIMITS

BURSTS_PER_POINT = 6
WARN_ERROR_CM = 1.0


class CalibrationError(ValueError):
    pass


@dataclass(frozen=True)
class Point:
    height_cm: float  # known water height above the probe
    raw: float


@dataclass(frozen=True)
class Fit:
    slope: float
    zero_cm: float
    worst_error_cm: float


def measure(sensor, settings, height_cm):
    readings = [take_reading(sensor, settings) for _ in range(BURSTS_PER_POINT)]
    for reading in readings:
        if reading.fault:
            raise CalibrationError(f"point not added, sensor fault: {reading.fault.value}")
    return Point(height_cm, sum(r.raw for r in readings) / len(readings))


def fit(points, settings):
    """Least-squares line from uncorrected readings to known heights."""
    heights = [p.height_cm for p in points]
    if len(set(heights)) < 2:
        raise CalibrationError("add points at 2 different heights or more first")
    columns = [ma_to_column(volts_to_ma(raw_to_volts(p.raw), settings.resistor_ohm))
               for p in points]
    mean_column = sum(columns) / len(columns)
    mean_height = sum(heights) / len(heights)
    spread = sum((c - mean_column) ** 2 for c in columns)
    if spread == 0:
        raise CalibrationError("the reading did not change between heights")
    slope = sum((c - mean_column) * (h - mean_height)
                for c, h in zip(columns, heights)) / spread
    lowest, highest = LIMITS["slope"]
    if not lowest <= slope <= highest:
        raise CalibrationError(f"slope {slope:.3f} is outside {lowest} to {highest}, "
                               "so a height was probably entered wrongly")
    zero_cm = mean_height - slope * mean_column
    worst = max(abs(slope * c + zero_cm - h) for c, h in zip(columns, heights))
    return Fit(slope, zero_cm, worst)


def apply(result, settings):
    return replace(settings, slope=result.slope, zero_cm=result.zero_cm,
                   calibrated_resistor_ohm=settings.resistor_ohm)
