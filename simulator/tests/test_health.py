import unittest

from sump.health import Fault, check


def check_current(raw, ma, valid=5):
    return check(valid, 5, raw, ma, low_ma=3.6, high_ma=20.4)


class HealthTest(unittest.TestCase):
    def test_believable_reading_has_no_fault(self):
        self.assertIsNone(check_current(11520, 7.2))

    def test_too_few_successful_readings_means_adc_missing(self):
        self.assertEqual(check_current(11520, 7.2, valid=2), Fault.ADC_MISSING)
        self.assertIsNone(check_current(11520, 7.2, valid=3))

    def test_no_readings_means_adc_missing(self):
        self.assertEqual(check_current(None, None, valid=0), Fault.ADC_MISSING)

    def test_top_code_is_saturated_rather_than_too_high(self):
        self.assertEqual(check_current(32767, 20.48), Fault.SATURATED)

    def test_current_limits(self):
        self.assertEqual(check_current(5744, 3.59), Fault.CURRENT_TOO_LOW)
        self.assertIsNone(check_current(5776, 3.61))
        self.assertIsNone(check_current(32624, 20.39))
        self.assertEqual(check_current(32656, 20.41), Fault.CURRENT_TOO_HIGH)
