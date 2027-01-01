import math
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from phase_ref import phase  # noqa: E402


class PhaseTest(unittest.TestCase):
    def test_null(self):
        self.assertEqual(phase([0.0] * 28, [0.0] * 28), ("sideways", 0.0))

    def test_bull_bear_symmetry(self):
        a = [0.01] * 28
        lb, zb = phase(a, a)
        ln, zn = phase([-x for x in a], [-x for x in a])
        self.assertEqual((lb, ln), ("bull", "bear"))
        self.assertAlmostEqual(zb, -zn)
        self.assertAlmostEqual(zb, math.sqrt(28))

    def test_gleichheit_grenze(self):
        # Ein Wert c, Rest 0: z = 1 genau -> bull; -1 -> bear
        x = [0.02] + [0.0] * 27
        self.assertEqual(phase(x, x), ("bull", 1.0))
        y = [-0.02] + [0.0] * 27
        self.assertEqual(phase(y, y), ("bear", -1.0))

    def test_sideways(self):
        x = [0.01, -0.01] * 14
        label, z = phase(x, x)
        self.assertEqual(label, "sideways")
        self.assertAlmostEqual(z, 0.0)

    def test_mittel(self):
        label, z = phase([0.02] + [0.0] * 27, [-0.02] + [0.0] * 27)
        self.assertEqual((label, z), ("sideways", 0.0))

    def test_laenge(self):
        for n in (0, 27, 29):
            with self.assertRaises(ValueError):
                phase([0.0] * n, [0.0] * 28)
            with self.assertRaises(ValueError):
                phase([0.0] * 28, [0.0] * n)

    def test_ungueltig(self):
        for bad in (True, None, float("nan"), float("inf"), "x"):
            v = [0.0] * 27 + [bad]
            with self.assertRaises(ValueError):
                phase(v, [0.0] * 28)
            with self.assertRaises(ValueError):
                phase([0.0] * 28, v)


if __name__ == "__main__":
    unittest.main()
