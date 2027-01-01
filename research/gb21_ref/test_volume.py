import unittest
from decimal import Decimal
from fractions import Fraction

from volume import rising


class RisingTests(unittest.TestCase):
    def test_strict_window_comparison(self):
        cases = [
            ([1] * 5 + [2] * 5 + [0], True),
            ([2] * 5 + [1] * 5 + [1000], False),
            ([1] * 10 + [1000], False),
            ([0] * 10 + [0], False),
            ([1, 2, 3, 4, 5, 0, 0, 0, 0, 16, 0], True),
        ]
        for values, expected in cases:
            with self.subTest(values=values):
                self.assertIs(rising(values), expected)

    def test_signal_minute_is_excluded_but_validated(self):
        for signal in (0, 999999):
            self.assertTrue(rising([1] * 5 + [2] * 5 + [signal]))
        for signal in (-1, float("nan"), float("inf"), None, True):
            with self.subTest(signal=signal), self.assertRaises(ValueError):
                rising([1] * 10 + [signal])

    def test_invalid_length_and_input(self):
        for values in (None, 42, [], [1] * 10, [1] * 12, iter([1] * 12)):
            with self.subTest(values=values), self.assertRaises(ValueError):
                rising(values)
        self.assertTrue(rising(iter([1] * 5 + [2] * 5 + [0])))

    def test_invalid_values_in_each_position(self):
        for invalid in (-1, float("nan"), float("inf"), float("-inf"),
                        Decimal("NaN"), Decimal("Infinity"), "1", None, True, 1j):
            for position in range(11):
                values = [1] * 11
                values[position] = invalid
                with self.subTest(invalid=invalid, position=position):
                    with self.assertRaises(ValueError):
                        rising(values)

    def test_finite_values_and_exact_sums(self):
        self.assertTrue(rising([10**400] * 5 + [10**400 + 1] * 5 + [0]))
        self.assertTrue(rising([1e308] * 5 + [1.1e308] * 5 + [0]))
        self.assertTrue(rising([Decimal("0.1")] * 5 + [Fraction(1, 5)] * 5 + [0]))
        self.assertFalse(rising([1e308] * 10 + [0]))


if __name__ == "__main__":
    unittest.main()
