import unittest
from decimal import Decimal
from fractions import Fraction

from pnl import pnl


class DailyPnlTests(unittest.TestCase):
    def test_synthetic_positions_and_price_gaps(self):
        cases = (
            # before, after, previous, execution, close, fees, expected
            (10, 10, 100, 120, 110, 0, 100),  # unchanged; gap cancels
            (10, 15, 100, 120, 110, 3, 47),  # buy after gap up
            (10, 4, 100, 80, 90, 2, -162),  # partial sale after gap down
            (10, 0, 100, 120, 80, 1, 199),  # complete exit
            (10, 0, 100, 80, 90, 0, -200),  # complete exit after gap down
            (0, 5, 100, 120, 130, 2, 48),  # new position
            (0, 0, 100, 120, 130, 2, -2),  # no position
            (2, 2, 100, 90, 80, 1, -41),  # loss and fees
        )
        for before, after, previous, execution, close, fees, expected in cases:
            with self.subTest(before=before, after=after, execution=execution):
                self.assertEqual(pnl(before, after, previous, execution, close, fees), expected)

    def test_unchanged_position_does_not_depend_on_execution(self):
        for execution in (1, 110, 1e308):
            with self.subTest(execution=execution):
                self.assertEqual(pnl(10, 10, 100, execution, 110, 1), 99)

    def test_numeric_scalars(self):
        self.assertAlmostEqual(
            pnl(Decimal("1.5"), Fraction(1, 2), 10, 12, 14, Decimal("0.25")),
            3.75,
        )

    def test_invalid_inputs(self):
        valid = [1, 1, 10, 11, 12, 0]
        for index in range(6):
            for value in (float("nan"), float("inf"), float("-inf"), None, "1", True, 1j, []):
                with self.subTest(index=index, value=value):
                    args = valid.copy()
                    args[index] = value
                    with self.assertRaises(ValueError):
                        pnl(*args)
        for index in range(6):
            with self.subTest(index=index, value=-1):
                args = valid.copy()
                args[index] = -1
                with self.assertRaises(ValueError):
                    pnl(*args)
        for index in (2, 3, 4):
            with self.subTest(index=index, value=0):
                args = valid.copy()
                args[index] = 0
                with self.assertRaises(ValueError):
                    pnl(*args)

    def test_overflow_rejected(self):
        with self.assertRaises(ValueError):
            pnl(10**400, 0, 1, 2, 3, 0)
        with self.assertRaises(ValueError):
            pnl(1e308, 0, 1, 10, 1, 0)


if __name__ == "__main__":
    unittest.main()
