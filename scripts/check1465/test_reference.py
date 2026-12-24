import math
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from reference import strength


class StrengthTest(unittest.TestCase):
    def test_beide(self):
        self.assertEqual(strength(0.05, 0.01, 0.02), (True, True, True))

    def test_nur_btc(self):
        self.assertEqual(strength(0.03, 0.01, 0.05), (True, False, False))

    def test_nur_eth(self):
        self.assertEqual(strength(0.03, 0.05, 0.01), (False, True, False))

    def test_keine(self):
        self.assertEqual(strength(-0.05, 0.01, 0.02), (False, False, False))

    def test_gleichstand_ist_nicht_strikt(self):
        self.assertEqual(strength(0.02, 0.02, 0.02), (False, False, False))
        self.assertEqual(strength(0.02, 0.02, 0.01), (False, True, False))

    def test_ergebnis_sind_bool(self):
        self.assertTrue(all(type(x) is bool for x in strength(1, 0, 0)))

    def test_ungueltig(self):
        for bad in (math.nan, math.inf, -math.inf, None, "0.1", True):
            for args in ((bad, 0.0, 0.0), (0.0, bad, 0.0), (0.0, 0.0, bad)):
                with self.assertRaises(ValueError):
                    strength(*args)


if __name__ == "__main__":
    unittest.main()
