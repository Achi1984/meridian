import unittest
from decimal import Decimal

from loss_ref import losses


class LossesTest(unittest.TestCase):
    def assert_result(self, returns, streak, drawdown, final):
        actual = losses(returns)
        self.assertEqual(actual[0], streak)
        self.assertIsInstance(actual[0], int)
        self.assertAlmostEqual(actual[1], drawdown)
        self.assertAlmostEqual(actual[2], final)

    def test_initial_loss_counts_from_starting_peak(self):
        self.assert_result([-0.2], 1, 0.2, 800)

    def test_reinvestment_and_new_peak(self):
        self.assert_result([0.5, -0.2, 0.25, -0.1, -0.1], 2, 0.2, 1215)

    def test_drawdown_uses_high_after_gain(self):
        self.assert_result([0.5, -0.5], 1, 0.5, 750)

    def test_zero_and_gains_break_negative_streak(self):
        self.assert_result([-0.1, -0.1, 0, -0.1, 0.1, -0.1], 2, 0.27829, 721.71)

    def test_no_losses(self):
        self.assert_result([0, 0.1, 0.2], 0, 0, 1320)

    def test_decimal_inputs(self):
        self.assertEqual(
            losses([Decimal("0.5"), Decimal("-0.2"), Decimal("-0.1")]),
            (2, Decimal("0.28"), Decimal("1080")),
        )

    def test_large_finite_decimal(self):
        self.assertEqual(losses([Decimal("1e400")]),
                         (0, Decimal(0), Decimal("1e403")))

    def test_invalid_inputs(self):
        for values in ([], [-1], [-1.1], [float("nan")], [float("inf")],
                       [float("-inf")], [Decimal("NaN")], [Decimal("Infinity")]):
            with self.subTest(values=values), self.assertRaises(ValueError):
                losses(values)


if __name__ == "__main__":
    unittest.main()
