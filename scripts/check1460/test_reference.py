import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from reference import pnl


class PnlTest(unittest.TestCase):
    def test_ohne_kosten(self):
        # 1000 USDT @100 -> 10 Stück; 5*(110-100) + 5*(120-100) = 150
        self.assertAlmostEqual(pnl(1000, 100, 110, 120, 0, 0, 0), 150.0)

    def test_gebuehren(self):
        # 1000 + 550 + 600 = 2150 Umsatz * 0,001 = 2,15
        self.assertAlmostEqual(pnl(1000, 100, 110, 120, 0.001, 0, 0), 147.85)

    def test_funding_hälftig_nach_verkauf(self):
        self.assertAlmostEqual(pnl(1000, 100, 110, 120, 0, 4, 6), 150 - 4 - 3)

    def test_funding_ertrag(self):
        self.assertAlmostEqual(pnl(1000, 100, 110, 120, 0, -2, -4), 150 + 2 + 2)

    def test_verlust(self):
        self.assertAlmostEqual(pnl(500, 50, 45, 40, 0, 0, 0), -75.0)

    def test_gleiche_preise(self):
        self.assertAlmostEqual(pnl(1000, 100, 100, 100, 0.001, 0, 0), -2.0)

    def test_float(self):
        self.assertIsInstance(pnl(1, 1, 1, 1, 0, 0, 0), float)


if __name__ == "__main__":
    unittest.main()
