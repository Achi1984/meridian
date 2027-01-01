import unittest

from cost import pnl


class PnlTests(unittest.TestCase):
    def test_long_pnl_charges_both_fills_and_funding(self):
        self.assertAlmostEqual(pnl(2, 100, 110, 1, 0.001, 1), 18.58)

    def test_short_pnl_and_negative_funding_credit(self):
        self.assertAlmostEqual(pnl(2, 100, 90, -1, 0.001, -1), 20.62)

    def test_rejects_nonpositive_quantity(self):
        with self.assertRaises(ValueError):
            pnl(0, 100, 110, 1, 0.001, 0)

    def test_rejects_invalid_side(self):
        with self.assertRaises(ValueError):
            pnl(1, 100, 110, 0, 0.001, 0)


if __name__ == "__main__":
    unittest.main()
