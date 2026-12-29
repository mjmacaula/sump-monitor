"""Loads, checks and saves settings."""

import json
import math
import os
from dataclasses import asdict, dataclass
from pathlib import Path


class SettingsError(ValueError):
    pass


# name: (lowest, highest)
LIMITS = {
    "resistor_ohm": (50, 102.4),  # above 102.4 ohm, 20 mA would exceed the 2.048 V range
    "slope": (0.9, 1.1),
    "zero_cm": (-math.inf, math.inf),
    "probe_offset_cm": (0, 200),
    "burst_size": (3, 25),
    "interval_s": (1, 60),
    "low_ma": (0, 4),
    "high_ma": (20, 25),
}


@dataclass(frozen=True)
class Settings:
    resistor_ohm: float = 100.0
    slope: float = 1.0
    zero_cm: float = 0.0
    probe_offset_cm: float = 0.0
    burst_size: int = 5
    interval_s: float = 5.0
    low_ma: float = 3.6  # placeholder until the probe's datasheet is checked
    high_ma: float = 20.4  # placeholder, as above
    calibrated_resistor_ohm: float | None = None  # resistor setting used for calibration

    def __post_init__(self):
        for name, (lowest, highest) in LIMITS.items():
            _check_number(name, getattr(self, name), lowest, highest)
        if not isinstance(self.burst_size, int):
            raise SettingsError("burst_size must be a whole number")
        if self.calibrated_resistor_ohm is not None:
            _check_number("calibrated_resistor_ohm", self.calibrated_resistor_ohm,
                          *LIMITS["resistor_ohm"])

    @property
    def needs_recalibration(self):
        return self.calibrated_resistor_ohm not in (None, self.resistor_ohm)


def _check_number(name, value, lowest, highest):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise SettingsError(f"{name} must be a number")
    if not lowest <= value <= highest:
        raise SettingsError(f"{name} must be between {lowest} and {highest}, not {value}")


def load(path):
    try:
        values = json.loads(Path(path).read_text(encoding="utf-8"))
    except FileNotFoundError:
        return Settings()
    except ValueError as error:
        raise SettingsError(f"{path} is not valid JSON: {error}") from error
    if not isinstance(values, dict):
        raise SettingsError(f"{path} must hold a JSON object")
    try:
        return Settings(**values)
    except TypeError as error:
        raise SettingsError(f"{path} has an unknown setting: {error}") from error


def save(settings, path):
    """Write a new file and swap it in, so an interrupted save cannot damage the old one."""
    temporary = Path(path).with_suffix(".tmp")
    temporary.write_text(json.dumps(asdict(settings), indent=2) + "\n", encoding="utf-8")
    os.replace(temporary, path)
