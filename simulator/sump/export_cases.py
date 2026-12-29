"""Writes the test cases that the later C++ version must match."""

import csv
from pathlib import Path

from sump.reading import from_burst
from sump.settings import Settings

DEFAULT_PATH = Path(__file__).resolve().parents[2] / "shared" / "test_cases.csv"

SETTING_COLUMNS = ["resistor_ohm", "slope", "zero_cm", "probe_offset_cm", "low_ma", "high_ma"]
BURST_COLUMNS = ["raw_1", "raw_2", "raw_3", "raw_4", "raw_5"]
RESULT_COLUMNS = ["raw", "volts", "ma", "depth_cm", "fault"]

CASES = [
    *((f"column_{cm}", [6400 + 256 * cm] * 5, Settings())
      for cm in (0, 10, 20, 25, 30, 35, 40, 50, 100)),
    ("one_glitch", [11518, 11521, 14900, 11519, 11520], Settings()),
    ("one_failed", [11523, None, 11520, 11522, 11521], Settings()),
    ("two_failed", [None, 11522, 11520, None, 11521], Settings()),
    ("slightly_below_zero", [6272] * 5, Settings()),
    ("calibrated", [12032] * 5, Settings(slope=0.99, zero_cm=-2)),
    ("offset", [11520] * 5, Settings(probe_offset_cm=5)),
    ("resistor_99", [11520] * 5, Settings(resistor_ohm=99)),
    ("three_failed", [None, 11520, None, 11520, None], Settings()),
    ("adc_missing", [None] * 5, Settings()),
    ("disconnected", [0] * 5, Settings()),
    ("negative", [-40] * 5, Settings()),
    ("just_too_low", [5759] * 5, Settings()),
    ("just_high_enough", [5761] * 5, Settings()),
    ("just_low_enough", [32639] * 5, Settings()),
    ("just_too_high", [32641] * 5, Settings()),
    ("saturated", [32767] * 5, Settings()),
]


def export(path=DEFAULT_PATH):
    with Path(path).open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(["name", *BURST_COLUMNS, *SETTING_COLUMNS, *RESULT_COLUMNS])
        for name, burst, settings in CASES:
            r = from_burst(burst, settings)
            writer.writerow([
                name, *burst, *(getattr(settings, c) for c in SETTING_COLUMNS), r.raw,
                *(None if v is None else round(v, 6) for v in (r.volts, r.ma, r.depth_cm)),
                r.fault.value if r.fault else None,
            ])
