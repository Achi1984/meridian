import math
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dd_ref import maxdd


class MaxDdTest(unittest.TestCase):
    def test_einfach(self):
        self.assertAlmostEqual(maxdd([100, 90]), 0.1)

    def test_steigend_und_kurz(self):
        self.assertEqual(maxdd([100, 110, 120]), 0.0)
        self.assertEqual(maxdd([100]), 0.0)
        self.assertEqual(maxdd([]), 0.0)

    def test_spitze_danach_tiefster(self):
        self.assertAlmostEqual(maxdd([100, 120, 60, 200, 150]), 0.5)

    def test_erholung_spaeterer_kleinerer_rueckgang(self):
        self.assertAlmostEqual(maxdd([100, 80, 100, 95]), 0.2)

    def test_ungueltig(self):
        for bad in ([100, 0], [100, -1], [100, math.nan], [100, math.inf]):
            with self.assertRaises(ValueError):
                maxdd(bad)


if __name__ == "__main__":
    unittest.main()
