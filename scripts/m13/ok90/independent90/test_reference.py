import math
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from reference import drawdown  # noqa: E402


class DrawdownTest(unittest.TestCase):
    def test_einfacher_rueckgang(self):
        self.assertAlmostEqual(drawdown([100, 90]), 10.0)

    def test_steigend_ist_null(self):
        self.assertEqual(drawdown([100, 110, 120]), 0.0)

    def test_einzelwert(self):
        self.assertEqual(drawdown([50]), 0.0)

    def test_maximum_wird_nachgefuehrt(self):
        self.assertAlmostEqual(drawdown([100, 200, 150, 120]), 40.0)

    def test_groesster_rueckgang_nicht_letzter(self):
        self.assertAlmostEqual(drawdown([100, 50, 100, 90]), 50.0)

    def test_generator(self):
        self.assertAlmostEqual(drawdown(x for x in (100, 80)), 20.0)

    def test_ungueltig(self):
        for bad in ([], [0], [-1, 5], [100, 0], [float("nan")],
                    [100, float("inf")], [100, None], ["100"], [True]):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    drawdown(bad)

    def test_ergebnis_positiv_und_endlich(self):
        r = drawdown([10, 1])
        self.assertTrue(math.isfinite(r))
        self.assertAlmostEqual(r, 90.0)


if __name__ == "__main__":
    unittest.main()
