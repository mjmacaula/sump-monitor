"""Stands in for the probe and ADS1115. Only used on the computer."""

import random

from sump.depth import COUNTS, FULL_SCALE_VOLTS

# fault name: loop current it produces
FAULT_MA = {"disconnected": 0.0, "high": 20.44, "saturated": 25.0}
FAULTS = ("adc", *FAULT_MA)
GLITCH_COUNTS = 3380


class FakeProbe:
    def __init__(self, depth_cm=0.0, slope=1.0, zero_cm=0.0, resistor_ohm=100.0,
                 noise_counts=0.0, fault=None, seed=None):
        self.depth_cm = depth_cm  # water height above the probe
        self.slope = slope
        self.zero_cm = zero_cm
        self.resistor_ohm = resistor_ohm  # true value, which settings may have wrong
        self.noise_counts = noise_counts
        self.fault = fault
        self._random = random.Random(seed)
        self._glitch_next = False

    def glitch(self):
        """Make the next single reading wrong."""
        self._glitch_next = True

    def read_raw(self):
        """Return one raw count, or None if the ADC does not answer."""
        if self.fault == "adc":
            return None
        if self.fault:
            ma = FAULT_MA[self.fault]
        else:
            ma = 4 + 0.16 * (self.slope * self.depth_cm + self.zero_cm)
        raw = ma / 1000 * self.resistor_ohm * COUNTS / FULL_SCALE_VOLTS
        raw += self._random.gauss(0, self.noise_counts)
        if self._glitch_next:
            raw += GLITCH_COUNTS
            self._glitch_next = False
        return max(-COUNTS, min(COUNTS - 1, round(raw)))
