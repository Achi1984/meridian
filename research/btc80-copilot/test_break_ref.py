import unittest

from break_ref import detect


class TestBreakoutReference(unittest.TestCase):
    def test_strict_breakouts_exclude_current_open(self):
        self.assertEqual(detect([10] * 20 + [11], 20, 20), [(20, 1)])
        self.assertEqual(detect([10] * 20 + [9], 20, 20), [(20, -1)])
        self.assertEqual(detect([10] * 21, 20, 20), [])

    def test_equal_high_and_low_are_not_breakouts(self):
        prices = [10, 20] * 10 + [20, 10]
        self.assertEqual(detect(prices, 20, 21), [])

    def test_previous_twenty_only_and_last_inclusive(self):
        prices = [100] + [10] * 20 + [11]
        self.assertEqual(detect(prices, 20, 21), [(21, 1)])
        self.assertEqual(detect(prices, 20, 20), [])

    def test_four_day_spacing_and_skipped_prices_in_window(self):
        prices = [10] * 20 + [11, 12, 13, 14, 14, 15, 9]
        self.assertEqual(detect(prices, 20, 26), [(20, 1), (25, 1)])
        self.assertEqual(detect([10] * 20 + [11, 9, 8, 7, 6], 20, 24),
                         [(20, 1), (24, -1)])

    def test_first_and_empty_range(self):
        prices = [10] * 20 + [11, 12]
        self.assertEqual(detect(prices, 21, 21), [(21, 1)])
        self.assertEqual(detect(prices, 21, 20), [])


if __name__ == "__main__":
    unittest.main()
