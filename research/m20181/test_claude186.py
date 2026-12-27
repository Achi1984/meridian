import os
import sys
import unittest
from fractions import Fraction

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from claude186 import allow


def series(r, n=21):
    out = [100.0]
    for _ in range(n - 1):
        out.append(out[-1] * (1 + r))
    return out


class Gate186(unittest.TestCase):
    def test_above_and_below(self):
        self.assertTrue(allow(series(0.003), 7))
        self.assertFalse(allow(series(0.001), 7))
        self.assertTrue(allow(series(0.003), 14))
        self.assertFalse(allow(series(0.002), 14))

    def test_strict_boundary(self):
        # konstante Rendite exakt 14 bp -> Schwelle bei bp=7, nicht strikt größer
        p = [Fraction(1)]
        for _ in range(20):
            p.append(p[-1] * Fraction(10014, 10000))
        self.assertFalse(allow(p, 7))
        p = [Fraction(1)]
        for _ in range(20):
            p.append(p[-1] * Fraction(10015, 10000))
        self.assertTrue(allow(p, 7))
        self.assertFalse(allow(p, 14))

    def test_mean_not_compound(self):
        # Mittel der Renditen +0,5 %, Endpreis unter Start
        p = [100.0]
        for i in range(20):
            p.append(p[-1] * (1.10 if i % 2 == 0 else 0.91))
        self.assertTrue(allow(p, 14))

    def test_invalid_prices(self):
        for bad in (None, float("nan"), float("inf"), 0, -1.0, "100", True):
            s = series(0.01)
            s[5] = bad
            self.assertFalse(allow(s, 7), bad)

    def test_invalid_length_and_bp(self):
        self.assertFalse(allow(series(0.01, 20), 7))
        self.assertFalse(allow(series(0.01, 22), 7))
        self.assertFalse(allow([], 7))
        self.assertFalse(allow(None, 7))
        for bp in (0, 8, 7.0, True, None, "7", -7):
            self.assertFalse(allow(series(0.01), bp), bp)


if __name__ == "__main__":
    unittest.main()
