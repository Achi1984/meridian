import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(__file__))
from risk_ref import risk


class RiskTest(unittest.TestCase):
    def test_empty(self):
        self.assertEqual(risk([]), (0, 0.0))

    def test_only_wins(self):
        self.assertEqual(risk([10, 20]), (0, 0.0))

    def test_zero_breaks_streak(self):
        self.assertEqual(risk([-1, -1, 0, -1])[0], 2)

    def test_longest_streak(self):
        self.assertEqual(risk([-1, 5, -1, -1, -1, 2])[0], 3)

    def test_drawdown_from_start(self):
        self.assertAlmostEqual(risk([-100])[1], 0.1)

    def test_drawdown_from_peak(self):
        # Peak 1200, Tief 900 -> 0.25
        self.assertAlmostEqual(risk([200, -300])[1], 0.25)

    def test_recovery_keeps_max(self):
        self.assertAlmostEqual(risk([-100, 500, -50])[1], 0.1)


if __name__ == "__main__":
    unittest.main()
