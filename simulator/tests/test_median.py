import unittest

from sump.median import median


class MedianTest(unittest.TestCase):
    def test_one_glitch_does_not_change_a_steady_reading(self):
        self.assertEqual(median([11518, 11521, 14900, 11519, 11520]), 11520)

    def test_even_count_uses_the_lower_middle_reading(self):
        self.assertEqual(median([40, 10, 30, 20]), 20)
