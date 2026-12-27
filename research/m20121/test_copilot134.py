import unittest
from decimal import Decimal

from copilot134 import pnl


class PartialPnlTests(unittest.TestCase):
    def test_allowed_fractions_and_signed_returns(self):
        for fraction, expected in ((0, -20), (0.5, 40), (1, 100)):
            with self.subTest(fraction=fraction):
                self.assertAlmostEqual(pnl(1000, 0.1, -0.02, fraction), expected)

    def test_same_return_and_zero_return(self):
        for fraction in (0, 0.5, 1):
            with self.subTest(fraction=fraction):
                self.assertAlmostEqual(pnl(200, 0.03, 0.03, fraction), 6)
                self.assertEqual(pnl(200, 0, 0, fraction), 0)

    def test_all_inputs_must_be_finite(self):
        for index in range(4):
            for invalid in (float("nan"), float("inf"), float("-inf"), Decimal("sNaN")):
                values = [100, 0.1, -0.1, 0.5]
                values[index] = invalid
                with self.subTest(index=index, invalid=invalid):
                    with self.assertRaises(ValueError):
                        pnl(*values)

    def test_invalid_inputs(self):
        for index, invalid in (
            (0, 0), (0, -1), (3, -0.5), (3, 0.25), (3, 2),
            (0, None), (1, "0.1"), (2, 1j), (3, True),
            (3, Decimal("0.50000000000000001")),
        ):
            values = [100, 0.1, -0.1, 0.5]
            values[index] = invalid
            with self.subTest(index=index, invalid=invalid):
                with self.assertRaises(ValueError):
                    pnl(*values)


if __name__ == "__main__":
    unittest.main()

