"""Synthetische Referenz für Filter und Paar (M19.196-199). Kein Betrieb."""
import unittest
from fractions import Fraction


def decide(fast, coin, prices):
    """prices: Symbol -> (close8hAgo, close4hAgo, closeNow).

    Rückgabe: (fast != "bear", Momentum-Filter, Breiten-Filter, stärkstes, schwächstes).
    """
    last, prev = {}, {}
    for sym, (c8, c4, c0) in prices.items():
        f8, f4, f0 = Fraction(str(c8)), Fraction(str(c4)), Fraction(str(c0))
        last[sym] = f0 / f4 - 1
        prev[sym] = f4 / f8 - 1
    momentum = last[coin] > 0 and last[coin] > prev[coin]
    median = sorted(last.values())[len(last) // 2]
    breadth = sum(1 for v in last.values() if v > 0) >= 3 and last[coin] > median
    order = sorted(last)  # alphabetisch
    strongest = max(order, key=lambda s: last[s])  # max: erstes Maximum
    weakest = min(order, key=lambda s: last[s])
    return (fast != "bear", momentum, breadth, strongest, weakest)


class DecideTest(unittest.TestCase):
    P = {
        "A": (100, 100, 102),
        "B": (100, 100, 101),
        "C": (100, 100, 100.5),
        "D": (100, 100, 99),
        "E": (100, 100, 98),
    }

    def test_basic(self):
        self.assertEqual(decide("bull", "A", self.P), (True, True, True, "A", "E"))
        self.assertEqual(decide("bear", "A", self.P)[0], False)
        self.assertEqual(decide("sideways", "A", self.P)[0], True)

    def test_coin_not_above_median(self):
        r = decide("bull", "D", self.P)
        self.assertEqual(r[1:3], (False, False))

    def test_momentum_needs_acceleration(self):
        p = dict(self.P, A=(100, 90, 99))  # prev +... 4h: 90/100=-10%, last +10%
        self.assertTrue(decide("bull", "A", p)[1])
        p = dict(self.P, A=(100, 101, 102.01))  # last 1% == prev 1%
        self.assertFalse(decide("bull", "A", p)[1])

    def test_breadth_needs_three_positive(self):
        p = {"A": (1, 1, 1.03), "B": (1, 1, 1.02), "C": (1, 1, 0.9),
             "D": (1, 1, 0.8), "E": (1, 1, 0.7)}
        self.assertFalse(decide("bull", "A", p)[2])

    def test_ties_alphabetical(self):
        p = {s: (1, 1, 1) for s in "EDCBA"}
        r = decide("bull", "A", p)
        self.assertEqual(r[3:], ("A", "A"))

    def test_exact_fractions(self):
        # Float: 1.1/1.0-1 != 0.1 exakt; Fraction(str) liefert exakt Gleichstand
        p = dict(self.P, A=(1.0, 1.1, 1.21))
        self.assertFalse(decide("bull", "A", p)[1])


if __name__ == "__main__":
    unittest.main()
