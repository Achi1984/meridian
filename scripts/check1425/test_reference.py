import unittest

from reference import pnl


class PnlTest(unittest.TestCase):
    def test_long_gewinn_ohne_kosten(self):
        self.assertAlmostEqual(pnl(1, 100, 110, 0, 0), 100.0)

    def test_short_gewinn_ohne_kosten(self):
        self.assertAlmostEqual(pnl(-1, 100, 90, 0, 0), 100.0)

    def test_gebuehr_auf_tatsaechlichen_umsatz(self):
        # Umsatz 1000 + 1100 = 2100, 0,1 % -> 2,1
        self.assertAlmostEqual(pnl(1, 100, 110, 0, 0.001), 100.0 - 2.1)
        # Short: Umsatz 1000 + 900 = 1900 -> 1,9
        self.assertAlmostEqual(pnl(-1, 100, 90, 0, 0.001), 100.0 - 1.9)

    def test_funding_long_bezahlt_short_erhaelt(self):
        self.assertAlmostEqual(pnl(1, 100, 100, 5, 0), -5.0)
        self.assertAlmostEqual(pnl(-1, 100, 100, 5, 0), 5.0)
        self.assertAlmostEqual(pnl(1, 100, 100, -5, 0), 5.0)

    def test_kombiniert(self):
        # Long 100 -> 95: -50, Funding -2, Gebühr 0,0005*(1000+950)=0,975
        self.assertAlmostEqual(pnl(1, 100, 95, 2, 0.0005), -50 - 2 - 0.975)

    def test_ungueltige_eingaben(self):
        with self.assertRaises(ValueError):
            pnl(0, 100, 100, 0, 0)
        with self.assertRaises(ValueError):
            pnl(1, 0, 100, 0, 0)


if __name__ == "__main__":
    unittest.main()
