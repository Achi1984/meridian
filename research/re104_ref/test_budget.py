import math
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from budget import factors  # noqa: E402


def reihe(amp):
    return [amp if i % 2 else -amp for i in range(252)]


class BudgetTest(unittest.TestCase):
    def test_kleinere_vol_ist_ziel(self):
        a, b = reihe(0.01), reihe(0.02)
        fa, fb = factors(a, b)
        self.assertAlmostEqual(fa, 1.0)
        self.assertAlmostEqual(fb, 0.5)

    def test_reihenfolge(self):
        fa, fb = factors(reihe(0.03), reihe(0.01))
        self.assertAlmostEqual(fa, 1 / 3)
        self.assertAlmostEqual(fb, 1.0)

    def test_gleiche_vol(self):
        self.assertEqual(factors(reihe(0.01), reihe(0.01)), (1.0, 1.0))

    def test_stichprobenvolatilitaet(self):
        a = reihe(0.01)
        va = math.sqrt(252 * 0.01**2 / 251)
        fa, fb = factors(a, reihe(0.02))
        self.assertAlmostEqual(fb, va / (2 * va))

    def test_null_vol(self):
        with self.assertRaises(ValueError):
            factors([0.0] * 252, reihe(0.01))
        with self.assertRaises(ValueError):
            factors(reihe(0.01), [0.001] * 252)

    def test_falsche_laenge(self):
        with self.assertRaises(ValueError):
            factors([0.01] * 10, reihe(0.01))


if __name__ == "__main__":
    unittest.main()
