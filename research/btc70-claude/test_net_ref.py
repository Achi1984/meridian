import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from net_ref import net  # noqa: E402


class NetRef(unittest.TestCase):
    def test_long_ohne_kosten(self):
        self.assertAlmostEqual(net(100, 110, 0, 1, 0, 1), 0.10)

    def test_short_gewinn(self):
        self.assertAlmostEqual(net(100, 90, 0, -1, 0, 1), 0.10)

    def test_hebel(self):
        self.assertAlmostEqual(net(100, 110, 0, 1, 0, 5), 0.50)

    def test_gebuehren(self):
        # 10 bp je Seite: 0.1 + 0.11 = 0.21 Preiseinheiten
        self.assertAlmostEqual(net(100, 110, 0, 1, 10, 1), (10 - 0.21) / 100)

    def test_carry_long_kostet(self):
        self.assertAlmostEqual(net(100, 100, 1, 1, 0, 1), -0.01)

    def test_carry_short_erhaelt(self):
        self.assertAlmostEqual(net(100, 100, 1, -1, 0, 1), 0.01)

    def test_negatives_carry_long_erhaelt(self):
        self.assertAlmostEqual(net(100, 100, -1, 1, 0, 1), 0.01)

    def test_kombination_short(self):
        # pnl 10, carry +2 (Short erhaelt), Gebuehr 0.19, Hebel 2
        self.assertAlmostEqual(net(100, 90, 2, -1, 10, 2), (10 + 2 - 0.19) / 50)

    def test_ungueltig(self):
        for args in [(100, 110, 0, 0, 0, 1), (0, 1, 0, 1, 0, 1),
                     (1, -1, 0, 1, 0, 1), (1, 1, 0, 1, 0, 0),
                     (1, 1, 0, 1, -1, 1), (1, 1, float("nan"), 1, 0, 1)]:
            with self.assertRaises(ValueError):
                net(*args)


if __name__ == "__main__":
    unittest.main()
