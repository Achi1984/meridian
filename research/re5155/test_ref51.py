import unittest

from ref51 import breakeven, pnl


class Ref51Test(unittest.TestCase):
    def test_zero_fee(self):
        self.assertAlmostEqual(pnl(1000, 100, 110, 0), 100.0)

    def test_fee_hand_computed(self):
        # f=0.001: Nominal 1000/1.001, Erlös = Nominal*1.1*0.999
        exp = 1000 / 1.001 * 1.1 * 0.999 - 1000
        self.assertAlmostEqual(pnl(1000, 100, 110, 10), exp)
        self.assertAlmostEqual(pnl(1000, 100, 110, 10), 97.8021978022, places=5)

    def test_flat_price_loses_both_fees(self):
        self.assertLess(pnl(1000, 100, 100, 7), -1.39)
        self.assertGreater(pnl(1000, 100, 100, 7), -1.40)

    def test_breakeven_roundtrip(self):
        for e, x in [(100, 100.5), (100, 101), (50, 50.37)]:
            self.assertAlmostEqual(pnl(1000, e, x, breakeven(e, x)), 0.0, places=9)

    def test_breakeven_values(self):
        self.assertAlmostEqual(breakeven(100, 100), 0.0)
        self.assertAlmostEqual(breakeven(100, 100.14), 6.9951, places=3)
        self.assertLess(breakeven(100, 99), 0)

    def test_invalid(self):
        with self.assertRaises(ValueError):
            pnl(1000, 0, 1, 7)
        with self.assertRaises(ValueError):
            breakeven(1, -1)


if __name__ == "__main__":
    unittest.main()
