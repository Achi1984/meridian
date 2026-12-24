import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from reference import threshold  # noqa: E402


def net_pnl(entry, side, credit, bps, price):
    c = bps / 10000.0
    x = price / entry
    return side * (x - 1) + credit - c * (1 + x)


class ThresholdTest(unittest.TestCase):
    def test_long_ohne_kosten_und_funding(self):
        self.assertAlmostEqual(threshold(100, 1, 0, 0), 90)

    def test_short_ohne_kosten_und_funding(self):
        self.assertAlmostEqual(threshold(100, -1, 0, 0), 110)

    def test_long_kosten_verengen_stopp(self):
        t = threshold(100, 1, 0, 10)
        self.assertGreater(t, 90)
        self.assertAlmostEqual(net_pnl(100, 1, 0, 10, t), -0.10)

    def test_long_funding_erhalten_kappt_bei_zehn_prozent(self):
        self.assertAlmostEqual(threshold(100, 1, 0.02, 10), 90)

    def test_short_kosten_verengen_stopp(self):
        t = threshold(100, -1, 0, 10)
        self.assertLess(t, 110)
        self.assertAlmostEqual(net_pnl(100, -1, 0, 10, t), -0.10)

    def test_short_funding_erhalten_kappt_bei_zehn_prozent(self):
        self.assertAlmostEqual(threshold(100, -1, 0.02, 10), 110)

    def test_gezahltes_funding_verengt_stopp(self):
        for side in (1, -1):
            t = threshold(100, side, -0.02, 10)
            self.assertAlmostEqual(net_pnl(100, side, -0.02, 10, t), -0.10)

    def test_kosten_ohne_funding_innerhalb_grenze(self):
        for side in (1, -1):
            t = threshold(100, side, 0, 20)
            self.assertAlmostEqual(net_pnl(100, side, 0, 20, t), -0.10)

    def test_short_nie_unter_null(self):
        self.assertEqual(threshold(100, -1, -5, 10), 0.0)

    def test_nie_weiter_als_zehn_prozent(self):
        self.assertAlmostEqual(threshold(50, 1, 0.5, 50), 45)
        self.assertAlmostEqual(threshold(50, -1, 0.5, 0), 55)

    def test_ungueltige_eingaben(self):
        with self.assertRaises(ValueError):
            threshold(100, 0, 0, 0)
        with self.assertRaises(ValueError):
            threshold(0, 1, 0, 0)


if __name__ == "__main__":
    unittest.main()
