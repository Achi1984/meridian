"""Synthetische Referenz M19.192-193: Warnung und Short-Auswahl. Kein Betrieb."""
import math
import unittest
from decimal import Decimal
from fractions import Fraction

DAY_MS = 86400000


def warn(t, rows):
    """True, wenn die fsum der Renditen mit t-28d <= exit_ms < t negativ ist."""
    lo = t - 28 * DAY_MS
    return math.fsum(r for e, r in rows if lo <= e < t) < 0


def _exact(x):
    if isinstance(x, Fraction):
        return x
    if isinstance(x, int):
        return Fraction(x)
    return Fraction(Decimal(str(x)))


def pick(data):
    """Symbol mit kleinster Quote close/min(lows) bei close < min(lows), sonst None."""
    best = None
    for sym in sorted(data):
        close, lows = data[sym]
        c = _exact(close)
        m = min(_exact(v) for v in lows)
        if c < m:
            q = c / m
            if best is None or q < best[0]:
                best = (q, sym)
    return best[1] if best else None


class T(unittest.TestCase):
    def test_warn(self):
        t = 100 * DAY_MS
        lo = t - 28 * DAY_MS
        self.assertTrue(warn(t, [(lo, -0.1)]))
        self.assertFalse(warn(t, [(lo - 1, -0.1)]))
        self.assertFalse(warn(t, [(t, -0.1)]))
        self.assertFalse(warn(t, []))
        self.assertFalse(warn(t, [(lo, 0.0)]))
        self.assertFalse(warn(t, [(lo, 0.1), (lo + 1, -0.1)]))
        self.assertFalse(warn(t, [(lo, 1e16), (lo + 1, 1.0), (lo + 2, -1e16)]))
        self.assertTrue(warn(t, [(lo, 0.1), (t, 9.0), (lo - 1, 9.0), (lo + 5, -0.2)]))

    def test_pick(self):
        lows = [10] * 20
        self.assertIsNone(pick({}))
        self.assertIsNone(pick({"A": (10, lows)}))
        self.assertEqual(pick({"A": (9, lows), "B": (5, lows), "C": (11, lows)}), "B")
        self.assertEqual(pick({"B": (5, lows), "A": (5, lows)}), "A")
        self.assertEqual(pick({"A": (9, lows), "B": (9, [10] * 19 + [20])}), "A")
        l2 = [3] + [9] * 19
        self.assertEqual(pick({"X": (2, l2), "Y": (4, [8] * 20)}), "Y")

    def test_exakt(self):
        self.assertEqual(pick({"A": (0.1 * 3, [1.0] * 20), "B": (0.3, [1.0] * 20)}), "B")
        self.assertIsNone(pick({"A": (0.1 + 0.2, [0.3] * 20)}))


if __name__ == "__main__":
    unittest.main()
