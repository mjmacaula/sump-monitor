import unittest
from dataclasses import replace

from sump.calibration import CalibrationError, Point, apply, fit, measure
from sump.fake_probe import FakeProbe
from sump.reading import take_reading
from sump.settings import Settings


def calibrate(probe, settings=Settings(), heights=(0, 10, 20, 40, 50)):
    points = []
    for height in heights:
        probe.depth_cm = height
        points.append(measure(probe, settings, height))
    result = fit(points, settings)
    return result, apply(result, settings)


class CalibrationTest(unittest.TestCase):
    def assert_accurate(self, probe, settings):
        for depth in range(0, 51, 5):
            probe.depth_cm = depth
            with self.subTest(depth):
                measured = take_reading(probe, settings).depth_cm
                self.assertAlmostEqual(measured, depth, delta=0.1)

    def test_finds_and_corrects_a_probe_reading_2_cm_high(self):
        probe = FakeProbe(zero_cm=2)
        result, settings = calibrate(probe)
        self.assertAlmostEqual(result.zero_cm, -2, places=2)
        self.assertAlmostEqual(result.slope, 1, places=3)
        self.assert_accurate(probe, settings)

    def test_corrects_a_101_ohm_resistor(self):
        probe = FakeProbe(resistor_ohm=101)
        _, settings = calibrate(probe)
        self.assert_accurate(probe, settings)

    def test_recalibrating_ignores_the_previous_calibration(self):
        probe = FakeProbe(zero_cm=2)
        first, settings = calibrate(probe)
        second, _ = calibrate(probe, settings)
        self.assertAlmostEqual(second.zero_cm, first.zero_cm)

    def test_probe_offset_does_not_change_the_calibration(self):
        plain, _ = calibrate(FakeProbe(zero_cm=2))
        moved, settings = calibrate(FakeProbe(zero_cm=2), Settings(probe_offset_cm=5))
        self.assertEqual(plain, moved)
        self.assertEqual(settings.probe_offset_cm, 5)

    def test_point_averages_noise(self):
        point = measure(FakeProbe(depth_cm=20, noise_counts=20), Settings(), 20)
        self.assertAlmostEqual(point.raw, 11520, delta=20)

    def test_faulty_points_are_refused(self):
        with self.assertRaisesRegex(CalibrationError, "current too low"):
            measure(FakeProbe(fault="disconnected"), Settings(), 20)

    def test_two_different_heights_are_required(self):
        for points in ([], [Point(20, 11520), Point(20, 11530)]):
            with self.subTest(points), self.assertRaisesRegex(CalibrationError, "2 different"):
                fit(points, Settings())

    def test_identical_readings_at_different_heights_are_refused(self):
        with self.assertRaises(CalibrationError):
            fit([Point(0, 6400), Point(20, 6400)], Settings())

    def test_unlikely_slope_is_refused(self):
        with self.assertRaisesRegex(CalibrationError, "slope"):
            fit([Point(0, 6400), Point(50, 11520)], Settings())

    def test_worst_error_is_reported(self):
        # 0, 20 and 40 cm, with the middle point read 3 cm high: residuals are -1, +2, -1
        points = [Point(0, 6400), Point(20, 6400 + 23 * 256), Point(40, 16640)]
        self.assertAlmostEqual(fit(points, Settings()).worst_error_cm, 2, places=1)

    def test_resistor_used_is_stored(self):
        _, settings = calibrate(FakeProbe(resistor_ohm=99), Settings(resistor_ohm=99))
        self.assertFalse(settings.needs_recalibration)
        self.assertTrue(replace(settings, resistor_ohm=100).needs_recalibration)
