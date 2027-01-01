import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from net_ref import net


class NetRef(unittest.TestCase):
    def test_long_gewinn(self):
        # qty 10, brutto 100, Gebühren 1 + 1,1, Funding 2
        self.assertAlmostEqual(net(1, 100, 110, 1000, 2, 10, 10), 100 - 2 - 1 - 1.1)

    def test_short_gewinn(self):
        self.assertAlmostEqual(net(-1, 100, 90, 1000, 0, 0, 0), 100)

    def test_short_verlust(self):
        self.assertAlmostEqual(net(-1, 100, 110, 1000, 0, 0, 0), -100)

    def test_funding_erhalten(self):
        self.assertAlmostEqual(net(1, 100, 100, 1000, -3, 0, 0), 3)

    def test_gebuehr_auf_ausstiegsnominal(self):
        self.assertAlmostEqual(net(1, 100, 200, 1000, 0, 0, 10), 1000 - 2)

    def test_ungueltig(self):
        with self.assertRaises(ValueError):
            net(0, 100, 100, 1, 0, 0, 0)


if __name__ == "__main__":
    unittest.main()
