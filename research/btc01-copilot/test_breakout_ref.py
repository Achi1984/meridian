import unittest

from breakout_ref import signals


class BreakoutSignalsTest(unittest.TestCase):
    def test_strict_boundaries_and_both_directions(self):
        prices = [10] * 20 + [10, 11, 12, 9, 8, 8, 7] + [10] * 4
        self.assertEqual(signals(prices, 20, 26), [(21, 1), (26, -1)])

    def test_cooldown_includes_days_before_exit_but_not_exit_day(self):
        prices = list(range(1, 21)) + [21, 22, 23, 24, 25, 1] + [10] * 4
        self.assertEqual(signals(prices, 20, 25), [(20, 1), (24, 1)])

    def test_first_and_last_are_inclusive_without_prior_cooldown(self):
        prices = list(range(1, 31))
        self.assertEqual(signals(prices, 21, 25), [(21, 1), (25, 1)])
        self.assertEqual(signals(prices, 25, 25), [(25, 1)])

    def test_window_excludes_current_open_and_older_history(self):
        prices = [100] + [10] * 20 + [11] + [10] * 4
        self.assertEqual(signals(prices, 21, 21), [(21, 1)])
        prices = [1] * 20 + [1] + [2] * 4
        self.assertEqual(signals(prices, 20, 20), [])

    def test_invalid_range_and_prices(self):
        prices = [10] * 25
        for first, last in [(19, 20), (21, 20), (20, 21), (20.0, 20), (20, True)]:
            with self.subTest(first=first, last=last):
                with self.assertRaises(ValueError):
                    signals(prices, first, last)
        for bad in [0, -1, float("nan"), float("inf"), float("-inf")]:
            with self.subTest(price=bad):
                invalid = prices.copy()
                invalid[-1] = bad
                with self.assertRaises(ValueError):
                    signals(invalid, 20, 20)


if __name__ == "__main__":
    unittest.main()
