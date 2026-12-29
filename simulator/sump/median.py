"""Picks the middle reading of a burst, so one glitch has no effect."""


def median(readings):
    """With an even count, use the lower middle one, so the result is always a real reading."""
    return sorted(readings)[(len(readings) - 1) // 2]
