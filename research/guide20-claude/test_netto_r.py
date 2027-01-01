import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from netto_r import net_r, cost_stress  # noqa: E402


class NettoR(unittest.TestCase):
    def test_long_short_basis(self):
        # Risiko = 10 + 0.16 = 10.16; Kosten = 0.0008*200 = 0.16
        self.assertAlmostEqual(net_r("long", 100, 100, 90), -0.16 / 10.16)
        self.assertAlmostEqual(net_r(-1, 100, 90, 110), (10 - 0.0008 * 190) / 10.16)

    def test_gap_ueber_stop(self):
        # Long, Stop 95, Gap-Exit 90: Verlust größer als 1R
        r = net_r("long", 100, 90, 95)
        self.assertAlmostEqual(r, (-10 - 0.0008 * 190) / 5.16)
        self.assertLess(r, -1)
        # Short, Gap nach oben
        self.assertLess(net_r("short", 100, 110, 105), -1)

    def test_funding_signiert(self):
        # negativer Cashflow (gezahlt) senkt R, positiver erhöht es
        base = net_r("long", 100, 100, 90)
        self.assertAlmostEqual(net_r("long", 100, 100, 90, funding=-0.5), base - 0.5 / 10.16)
        self.assertAlmostEqual(net_r("short", 100, 100, 90, funding=0.5), net_r("short", 100, 100, 90) + 0.5 / 10.16)

    def test_kostenstress(self):
        s = cost_stress("long", 100, 102, 98, funding=-0.1)
        risk = 2 + 0.16
        self.assertAlmostEqual(s["cost_0.0008"], (2 - 0.1 - 0.0008 * 202) / risk)
        self.assertAlmostEqual(s["cost_0.0016"], (2 - 0.1 - 0.0016 * 202) / risk)
        self.assertAlmostEqual(s["cost_0.0016_slip3"], (2 - 0.1 - 0.0030 * 202) / risk)
        self.assertGreater(s["cost_0.0008"], s["cost_0.0016"])
        self.assertGreater(s["cost_0.0016"], s["cost_0.0016_slip3"])

    def test_eingaben(self):
        with self.assertRaises(ValueError):
            net_r("flat", 100, 100, 90)
        with self.assertRaises(ValueError):
            net_r("long", 0, 100, 90)


if __name__ == "__main__":
    unittest.main()
