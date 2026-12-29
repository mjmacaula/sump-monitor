import unittest

from sump.fake_probe import FakeProbe


class FakeProbeTest(unittest.TestCase):
    def test_perfect_probe_gives_the_expected_counts(self):
        for depth, raw in [(0, 6400), (20, 11520), (100, 32000)]:
            with self.subTest(depth):
                self.assertEqual(FakeProbe(depth_cm=depth).read_raw(), raw)

    def test_zero_error_shifts_the_count(self):
        self.assertEqual(FakeProbe(depth_cm=20, zero_cm=2).read_raw(), 12032)

    def test_slope_error_scales_the_water_height(self):
        self.assertEqual(FakeProbe(depth_cm=20, slope=1.05).read_raw(), 11776)

    def test_true_resistor_changes_the_count(self):
        self.assertEqual(FakeProbe(depth_cm=20, resistor_ohm=101).read_raw(), 11635)

    def test_glitch_affects_one_reading_only(self):
        probe = FakeProbe(depth_cm=20)
        probe.glitch()
        self.assertNotEqual(probe.read_raw(), 11520)
        self.assertEqual(probe.read_raw(), 11520)

    def test_noise_is_repeatable_with_the_same_seed(self):
        def readings(seed):
            probe = FakeProbe(depth_cm=20, noise_counts=10, seed=seed)
            return [probe.read_raw() for _ in range(20)]

        self.assertEqual(readings(1), readings(1))
        self.assertGreater(len(set(readings(1))), 1)

    def test_deep_water_stops_at_the_top_count(self):
        self.assertEqual(FakeProbe(depth_cm=200).read_raw(), 32767)

    def test_missing_adc_gives_no_reading(self):
        self.assertIsNone(FakeProbe(fault="adc").read_raw())
