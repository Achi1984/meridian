import math
import os
import random
import sys
import unittest
from datetime import date, timedelta

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import counter_calc as c


def series(n, f):
    v, out = 1000.0, []
    for i in range(n):
        v *= 1 + f(i)
        out.append(v)
    return out


def dates(n):
    d = date(2020, 1, 1)
    return [(d + timedelta(days=i)).isoformat() for i in range(n)]


class T(unittest.TestCase):
    def test_returns_first(self):
        r = c.net_returns([1010.0, 1111.0])
        self.assertAlmostEqual(r[0], 0.01)
        self.assertAlmostEqual(r[1], 0.1)

    def test_constant_return_weight_one(self):
        r = c.net_returns(series(400, lambda i: 0.001))
        self.assertAlmostEqual(c.weight(r, 300), 1.0)  # vol ~0 -> 1 / Deckel

    def test_weight_uses_only_t_minus_2(self):
        rng = random.Random(1)
        v = series(400, lambda i: rng.gauss(0, 0.02))
        r = c.net_returns(v)
        w = c.weight(r, 300)
        r2 = list(r)
        r2[299] = 5.0
        r2[300] = -0.5
        self.assertEqual(w, c.weight(r2, 300))
        r2[298] = 0.3
        self.assertNotEqual(w, c.weight(r2, 300))
        self.assertLess(w, 1.0)

    def test_weight_formula(self):
        import statistics
        rng = random.Random(2)
        r = [rng.gauss(0, 0.02) for _ in range(301)]
        vol = statistics.stdev(r[47:299]) * math.sqrt(252)  # t=300: 47..298
        self.assertAlmostEqual(c.weight(r, 300), min(1.0, 0.05 / vol))

    def test_zero_cost_flat_growth(self):
        n = 400
        v = series(n, lambda i: 0.001)
        eq, cagr, days = c.run(dates(n), v, 0.0)
        self.assertAlmostEqual(eq, 1.001 ** (n - c.FIRST), places=9)
        self.assertEqual(days, n - c.FIRST)
        self.assertAlmostEqual(cagr, eq ** (365.25 / days) - 1)

    def test_costs_entry_and_liquidation(self):
        n = c.FIRST + 1  # genau ein Handelstag, Rendite 0, w = 1
        eq, _, days = c.run(dates(n), series(n, lambda i: 0.0), 0.001)
        self.assertAlmostEqual(eq, 1 - 0.001 - 0.001, places=12)
        self.assertEqual(days, 1)

    def test_drift_cost_second_day(self):
        n = c.FIRST + 2
        eq, _, _ = c.run(dates(n), series(n, lambda i: 0.0), 0.001)
        drift = 1.0 / (1 - 0.001)
        day1 = 1 - 0.001
        day2 = 1 - 0.001 * abs(1 - drift) - 0.001
        self.assertAlmostEqual(eq, day1 * day2, places=12)

    def test_too_short(self):
        with self.assertRaises(ValueError):
            c.run(dates(200), series(200, lambda i: 0.001), 0.001)


if __name__ == "__main__":
    unittest.main()
