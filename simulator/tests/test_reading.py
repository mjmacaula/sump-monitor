import unittest

from sump.fake_probe import FakeProbe
from sump.health import Fault
from sump.reading import from_burst, take_reading
from sump.settings import Settings


class ReadingTest(unittest.TestCase):
    def test_healthy_reading(self):
        r = take_reading(FakeProbe(depth_cm=20), Settings())
        self.assertEqual((r.raw, r.fault), (11520, None))
        self.assertAlmostEqual(r.volts, 0.72)
        self.assertAlmostEqual(r.ma, 7.2)
        self.assertAlmostEqual(r.depth_cm, 20)

    def test_every_fault_is_named_and_has_no_depth(self):
        for name, fault in [
            ("adc", Fault.ADC_MISSING), ("saturated", Fault.SATURATED),
            ("disconnected", Fault.CURRENT_TOO_LOW), ("high", Fault.CURRENT_TOO_HIGH),
        ]:
            with self.subTest(name):
                r = take_reading(FakeProbe(depth_cm=20, fault=name), Settings())
                self.assertEqual(r.fault, fault)
                self.assertIsNone(r.depth_cm)

    def test_one_glitch_does_not_change_the_depth(self):
        probe = FakeProbe(depth_cm=20)
        probe.glitch()
        self.assertAlmostEqual(take_reading(probe, Settings()).depth_cm, 20)

    def test_failed_readings_are_left_out_of_the_median(self):
        self.assertEqual(from_burst([None, 11520, None, 11521, 11522], Settings()).raw, 11521)

    def test_fault_limits_come_from_settings(self):
        r = from_burst([5920] * 5, Settings(low_ma=3.8))  # 3.7 mA
        self.assertEqual(r.fault, Fault.CURRENT_TOO_LOW)

    def test_offset_shifts_depth(self):
        r = take_reading(FakeProbe(depth_cm=20), Settings(probe_offset_cm=5))
        self.assertAlmostEqual(r.depth_cm, 25)
