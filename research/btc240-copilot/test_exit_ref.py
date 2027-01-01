import math
import unittest

from exit_ref import minutes


class MinutesTest(unittest.TestCase):
    def test_exact_threshold_at_each_interval(self):
        for index in range(1, 8):
            with self.subTest(index=index):
                prices = [100.0] * 8
                prices[index] = 99.0
                self.assertEqual(minutes(prices), index * 15)

    def test_first_drop_wins_and_uses_signal_baseline(self):
        self.assertEqual(minutes([100.0, 110.0, 99.5, 98.0, 97.0, 100.0, 100.0, 100.0]), 45)

    def test_no_drop_and_just_above_threshold(self):
        self.assertEqual(minutes([100.0, 99.01, 100.0, 105.0, 99.5, 100.0, 100.0, 100.0]), 120)
        self.assertEqual(minutes([math.ulp(0.0)] * 8), 120)

    def test_rounded_threshold_does_not_create_false_exit(self):
        baseline = 1e-300
        rounded_threshold = baseline * 0.99
        self.assertEqual(minutes([baseline, rounded_threshold] + [baseline] * 6), 120)
        self.assertEqual(minutes([baseline, math.nextafter(rounded_threshold, 0.0)] + [baseline] * 6), 15)

    def test_requires_exactly_eight_prices(self):
        for count in (0, 7, 9):
            with self.subTest(count=count), self.assertRaises(ValueError):
                minutes([100.0] * count)

    def test_rejects_non_float_prices(self):
        for price in (100, True, "100", None):
            with self.subTest(price=price), self.assertRaises(TypeError):
                minutes([100.0, 99.0, 100.0, 100.0, 100.0, 100.0, 100.0, price])

    def test_rejects_non_positive_or_non_finite_prices(self):
        for price in (0.0, -1.0, float("nan"), float("inf"), -float("inf")):
            with self.subTest(price=price), self.assertRaises(ValueError):
                minutes([100.0, 99.0, 100.0, 100.0, 100.0, 100.0, 100.0, price])


if __name__ == "__main__":
    unittest.main()
