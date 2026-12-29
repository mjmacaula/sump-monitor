"""Converts a raw ADS1115 count to volts, mA and centimetres."""

FULL_SCALE_VOLTS = 2.048  # the ADS1115 range used
COUNTS = 32768


def raw_to_volts(raw):
    return raw * FULL_SCALE_VOLTS / COUNTS


def volts_to_ma(volts, resistor_ohm):
    return volts * 1000 / resistor_ohm


def ma_to_column(ma):
    """Water height above the probe: 4 mA is 0 cm and 20 mA is 100 cm."""
    return (ma - 4) * 100 / 16


def column_to_depth(column_cm, slope, zero_cm, offset_cm):
    """Apply the calibration, then the probe's height above the pit bottom."""
    return slope * column_cm + zero_cm + offset_cm
