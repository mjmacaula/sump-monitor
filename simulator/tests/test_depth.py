import unittest

from sump.depth import column_to_depth, ma_to_column, raw_to_volts, volts_to_ma


class DepthTest(unittest.TestCase):
    def test_matches_the_hand_calculated_table_in_background_md(self):
        table = [
            (6400, 0.400, 4.0, 0), (8960, 0.560, 5.6, 10),
            (11520, 0.720, 7.2, 20), (12800, 0.800, 8.0, 25),
            (14080, 0.880, 8.8, 30), (15360, 0.960, 9.6, 35),
            (16640, 1.040, 10.4, 40), (19200, 1.200, 12.0, 50),
            (32000, 2.000, 20.0, 100),
        ]
        for raw, volts, ma, cm in table:
            with self.subTest(raw=raw):
                self.assertAlmostEqual(raw_to_volts(raw), volts)
                self.assertAlmostEqual(volts_to_ma(volts, 100), ma)
                self.assertAlmostEqual(ma_to_column(ma), cm)

    def test_current_uses_the_resistor_value(self):
        self.assertAlmostEqual(volts_to_ma(0.99, 99), 10.0)

    def test_calibration_then_offset_are_applied(self):
        self.assertAlmostEqual(column_to_depth(20, slope=1.05, zero_cm=-2, offset_cm=3), 22.0)

    def test_below_zero_is_not_hidden(self):
        self.assertAlmostEqual(column_to_depth(ma_to_column(3.92), 1, 0, 0), -0.5)
