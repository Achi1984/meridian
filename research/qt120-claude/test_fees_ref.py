import os
import random
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fees_ref import rebalance  # noqa: E402


class RebalanceTest(unittest.TestCase):
    def check(self, values, cash, weights, fee):
        nv, nc, f = rebalance(values, cash, weights, fee)
        total = sum(values) + cash
        self.assertAlmostEqual(sum(nv) + nc + f, total, delta=1e-9 * max(1, total))
        t = sum(nv) + nc
        for n, w in zip(nv, weights):
            self.assertAlmostEqual(n, w * t, delta=1e-9 * max(1, total))
        turnover = sum(abs(n - v) for n, v in zip(nv, values))
        self.assertAlmostEqual(f, fee * turnover, delta=1e-9 * max(1, total))
        self.assertGreaterEqual(nc, 0)
        return nv, nc, f

    def test_zero_fee(self):
        nv, nc, f = self.check([600, 400], 0, [0.5, 0.5], 0.0)
        self.assertAlmostEqual(nv[0], 500)
        self.assertAlmostEqual(nv[1], 500)
        self.assertEqual(f, 0)

    def test_simple_fee(self):
        nv, nc, f = self.check([600, 400], 0, [0.5, 0.5], 0.01)
        self.assertLess(sum(nv), 1000)
        self.assertGreater(f, 0)
        self.assertAlmostEqual(nv[0], nv[1])

    def test_from_cash(self):
        # Nur Kauf: T + f*w*T = V  ->  T = V/(1+f*w)
        nv, nc, f = self.check([0], 1000, [1.0], 0.01)
        self.assertAlmostEqual(nv[0], 1000 / 1.01, places=9)
        self.assertAlmostEqual(nc, 0, places=9)

    def test_full_sale(self):
        nv, nc, f = self.check([1000], 0, [0.0], 0.001)
        self.assertEqual(nv, [0.0])
        self.assertAlmostEqual(nc, 999, places=9)
        self.assertAlmostEqual(f, 1, places=9)

    def test_partial_weights_keep_cash(self):
        nv, nc, f = self.check([300, 300], 400, [0.3, 0.3], 0.002)
        self.assertGreater(nc, 0.4 * 1000 * 0.99)

    def test_already_on_target(self):
        nv, nc, f = self.check([500, 500], 0, [0.5, 0.5], 0.01)
        self.assertAlmostEqual(f, 0, places=9)

    def test_zero_values_and_total(self):
        self.assertEqual(rebalance([0, 0], 0, [0.5, 0.5], 0.01), ([0.0, 0.0], 0.0, 0.0))
        self.assertEqual(rebalance([], 100, [], 0.01), ([], 100.0, 0.0))

    def test_high_fee(self):
        self.check([100, 900], 0, [0.9, 0.1], 0.99)

    def test_random(self):
        rng = random.Random(7)
        for _ in range(300):
            n = rng.randint(1, 6)
            values = [rng.choice([0, rng.uniform(0, 1e6)]) for _ in range(n)]
            cash = rng.choice([0, rng.uniform(0, 1e6)])
            raw = [rng.random() for _ in range(n)]
            scale = rng.uniform(0, 1) / sum(raw)
            weights = [r * scale for r in raw]
            self.check(values, cash, weights, rng.uniform(0, 0.05))

    def test_invalid(self):
        bad = [
            ([1], 0, [0.5, 0.5], 0.01),
            ([-1], 0, [1], 0.01),
            ([1], -1, [1], 0.01),
            ([1], 0, [1.1], 0.01),
            ([1], 0, [-0.1], 0.01),
            ([1], 0, [1], 1),
            ([1], 0, [1], -0.01),
            ([float("nan")], 0, [1], 0.01),
        ]
        for args in bad:
            with self.assertRaises(ValueError, msg=str(args)):
                rebalance(*args)


if __name__ == "__main__":
    unittest.main()
