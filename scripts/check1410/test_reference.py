import math
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from reference import reconcile  # noqa: E402


class ReconcileTest(unittest.TestCase):
    def test_exact(self):
        self.assertEqual(reconcile(1000.0, 1050.0, 40.0, 10.0), 0.0)

    def test_rest_positive_und_negativ(self):
        self.assertAlmostEqual(reconcile(1000, 1060, 40, 10), 10.0)
        self.assertAlmostEqual(reconcile(1000, 1040, 40, 10), -10.0)

    def test_verluste(self):
        self.assertAlmostEqual(reconcile(1000, 940, -50, -10), 0.0)

    def test_rueckgabe_float(self):
        self.assertIsInstance(reconcile(1, 2, 0, 1), float)

    def test_nicht_endlich(self):
        for bad in (math.nan, math.inf, -math.inf):
            for i in range(4):
                args = [1.0, 2.0, 0.5, 0.5]
                args[i] = bad
                with self.assertRaises(ValueError):
                    reconcile(*args)

    def test_falscher_typ(self):
        with self.assertRaises(ValueError):
            reconcile("1", 2, 0, 0)
        with self.assertRaises(ValueError):
            reconcile(True, 2, 0, 0)


if __name__ == "__main__":
    unittest.main()
