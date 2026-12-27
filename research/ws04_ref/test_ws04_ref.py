import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ws04_ref import step


class StepTest(unittest.TestCase):
    def test_vorgabe_fall(self):
        ret, w = step([1, 0], [0, 1], [0, 0], fee=0.001)
        buy = 0.24975 / 1.001
        fees = 0.001 * (0.25 + buy)
        self.assertAlmostEqual(ret, -fees, places=12)
        nav = 1 - fees
        self.assertAlmostEqual(w[0], 0.75 / nav, places=12)
        self.assertAlmostEqual(w[1], buy / nav, places=12)
        self.assertAlmostEqual(sum(w), 1.0, places=12)

    def test_ohne_handel(self):
        ret, w = step([0.5, 0.5], [0.5, 0.5], [0.1, -0.1])
        self.assertAlmostEqual(ret, 0.0, places=12)
        self.assertAlmostEqual(w[0], 0.55 / 1.0, places=12)

    def test_cash_begrenzt_kauf(self):
        ret, w = step([0, 0], [0.25, 0.25], [0, 0], fee=0.0)
        self.assertAlmostEqual(ret, 0.0, places=12)
        self.assertEqual(w, [0.25, 0.25])

    def test_kein_cash_kein_kauf(self):
        _, w = step([0.5, 0.5], [0.25, 0.75], [0, 0], fee=0.0)
        self.assertAlmostEqual(w[0], 0.25)
        self.assertAlmostEqual(w[1], 0.75)

    def test_laengenfehler(self):
        with self.assertRaises(ValueError):
            step([1], [1, 0], [0])


if __name__ == "__main__":
    unittest.main()
