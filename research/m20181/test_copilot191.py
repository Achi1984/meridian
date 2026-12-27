import itertools
import unittest
from decimal import Decimal
from fractions import Fraction

from copilot191 import bounds


class BoundsTests(unittest.TestCase):
    def test_all_selection_sizes_match_enumeration(self):
        for values in ([], [-5, -1, 2, 2, 7], [3, 3, 3], [-9, -4]):
            for k in range(len(values) + 1):
                with self.subTest(values=values, k=k):
                    sums = [sum(selection) for selection in itertools.combinations(values, k)]
                    self.assertEqual(
                        bounds(values, k),
                        (min(sums), Fraction(sum(sums), len(sums)), max(sums)),
                    )

    def test_finite_numeric_inputs_are_exact_and_not_mutated(self):
        values = [Decimal("0.1"), Fraction(1, 3), -0.5]
        original = values[:]
        self.assertEqual(bounds(values, 2), (
            Fraction(-2, 5), Fraction(-2, 45), Fraction(13, 30)
        ))
        self.assertEqual(values, original)

    def test_large_values_and_cancellation(self):
        large = 10 ** 400
        self.assertEqual(bounds([large, large, -large], 2), (
            0, Fraction(2 * large, 3), 2 * large
        ))
        self.assertEqual(bounds([1e308, 1e308, -1e308], 3)[1], Fraction(1e308))

    def test_iterator_is_consumed_once(self):
        self.assertEqual(bounds(iter([4, -2, 1]), 1), (-2, 1, 4))

    def test_invalid_k(self):
        for k in (-1, 3, 0.0, 1.0, True, None, "1"):
            with self.subTest(k=k), self.assertRaises(ValueError):
                bounds([1, 2], k)

    def test_invalid_values_even_when_selecting_none(self):
        for values in (None, [float("nan")], [float("inf")], [-float("inf")],
                       [Decimal("NaN")], [Decimal("Infinity")], [True], ["1"],
                       [1 + 0j], [None]):
            with self.subTest(values=values), self.assertRaises(ValueError):
                bounds(values, 0)


if __name__ == "__main__":
    unittest.main()
