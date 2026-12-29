import unittest

from sump.timer import SampleTimer


class SampleTimerTest(unittest.TestCase):
    def test_first_sample_is_due_immediately(self):
        self.assertEqual(SampleTimer(5, now=100).wait(100), 0)

    def test_slow_readings_do_not_make_the_schedule_drift(self):
        timer = SampleTimer(5, now=100)
        timer.sampled(now=101.5)
        self.assertEqual(timer.wait(101.5), 3.5)
        timer.sampled(now=106)
        self.assertEqual(timer.wait(106), 4)

    def test_missed_slots_are_skipped_instead_of_bunching_up(self):
        timer = SampleTimer(5, now=100)
        timer.sampled(now=117)
        self.assertEqual(timer.wait(117), 3)
