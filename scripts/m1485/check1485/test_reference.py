import math
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from reference import net  # noqa: E402


class NetTest(unittest.TestCase):
    def test_long_gewinn_ohne_kosten(self):
        self.assertAlmostEqual(net(100, 110, 0, 0, "long"), 10.0)

    def test_short_gewinn_ohne_kosten(self):
        self.assertAlmostEqual(net(100, 90, 0, 0, "short"), 10.0)

    def test_short_verlust(self):
        self.assertAlmostEqual(net(100, 110, 0, 0, "short"), -10.0)

    def test_funding_vorzeichen(self):
        self.assertAlmostEqual(net(100, 100, 2, 0, "long"), -2.0)
        self.assertAlmostEqual(net(100, 100, 2, 0, "short"), 2.0)
        self.assertAlmostEqual(net(100, 100, -2, 0, "long"), 2.0)
        self.assertAlmostEqual(net(100, 100, -2, 0, "short"), -2.0)

    def test_gebuehr_je_seite_auf_jeweiliges_nominal(self):
        # 10 bps: Einstieg 100 -> 0,1; Ausstieg 200 -> 0,2
        self.assertAlmostEqual(net(50, 100, 0, 10, "long"), 100.0 - 0.3)
        # Short: Brutto -100, Ausstieg-Nominal 200
        self.assertAlmostEqual(net(50, 100, 0, 10, "short"), -100.0 - 0.3)

    def test_kombiniert(self):
        erwartet = 5.0 - 1.0 - 0.001 * (100 + 105)
        self.assertAlmostEqual(net(100, 105, 1, 10, "long"), erwartet)

    def test_ungueltige_seite(self):
        for s in ("LONG", "", None, "buy"):
            with self.assertRaises(ValueError):
                net(100, 100, 0, 0, s)

    def test_ungueltige_zahlen(self):
        schlecht = [0, -1, math.nan, math.inf, True, "1", None]
        for w in schlecht:
            with self.assertRaises(ValueError):
                net(w, 100, 0, 0, "long")
            with self.assertRaises(ValueError):
                net(100, w, 0, 0, "long")
        for w in (math.nan, math.inf, -math.inf, True, "1", None):
            with self.assertRaises(ValueError):
                net(100, 100, w, 0, "long")
        for w in (-0.1, math.nan, math.inf, True, "1", None):
            with self.assertRaises(ValueError):
                net(100, 100, 0, w, "long")


if __name__ == "__main__":
    unittest.main()
