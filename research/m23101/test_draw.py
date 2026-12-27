import math
import unittest
from decimal import Decimal
from fractions import Fraction

from draw import drawdown


class DrawdownTests(unittest.TestCase):
    def test_no_loss(self):
        for values in ([100], [100, 100, 120, 150]):
            with self.subTest(values=values):
                self.assertEqual(drawdown(values), 0)

    def test_maximum_is_measured_from_prior_peak(self):
        self.assertAlmostEqual(drawdown([100, 80, 120, 90, 110]), 25)
        self.assertAlmostEqual(drawdown([100, 50, 200, 150]), 50)
        self.assertAlmostEqual(drawdown([100, 110, 99]), 10)

    def test_numeric_extremes_and_exact_numbers(self):
        self.assertAlmostEqual(drawdown([10**400, 5 * 10**399]), 50)
        self.assertAlmostEqual(drawdown([1e308, 1e-308]), 100)
        self.assertAlmostEqual(drawdown([Decimal("0.3"), Fraction(1, 5)]), 100 / 3)
        self.assertGreater(drawdown([1.0, math.nextafter(1.0, 0.0)]), 0)
        self.assertEqual(drawdown([10**400, 10**400 - 1]), Fraction(1, 10**398))

    def test_invalid_inputs(self):
        for values in (None, (), [], "100", 100, [0], [-1], [True], ["1"],
                       [None], [1 + 0j], [float("nan")], [float("inf")],
                       [float("-inf")], [Decimal("NaN")], [1, 0]):
            with self.subTest(values=values):
                with self.assertRaises(ValueError):
                    drawdown(values)


if __name__ == "__main__":
    unittest.main()
