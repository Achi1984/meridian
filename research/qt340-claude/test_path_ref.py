import math
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from path_ref import replay  # noqa: E402


class PathRefTest(unittest.TestCase):
    def test_short_history_zero_and_reference_added(self):
        out = replay([0.01] * 28, [0.02, 0.02, 0.02])
        self.assertEqual(out[0], (0.0, 1000.0))
        self.assertEqual(out[1], (0.0, 1000.0))  # 30 Werte erst vor drittem Ereignis
        self.assertGreater(out[2][0], 0)

    def test_nonpositive_mean_zero(self):
        out = replay([0.01, -0.01] * 20, [0.05])
        self.assertEqual(out, [(0.0, 1000.0)])

    def test_weight_cap_and_capital(self):
        h = [0.02, 0.01] * 30
        (w, c), = replay(h, [0.1])
        self.assertEqual(w, 0.01)
        self.assertAlmostEqual(c, 1000 * 1.001)

    def test_interior_optimum(self):
        h = [0.5, -0.4] * 20  # Mittel 0.05, Optimum f<1
        (w, _), = replay(h, [0.0])
        f = 0.0
        g = lambda x: sum(r / (1 + x * r) for r in h)
        lo, hi = 0.0, 1.0
        for _ in range(80):
            m = (lo + hi) / 2
            lo, hi = (m, hi) if g(m) > 0 else (lo, m)
        f = lo
        self.assertAlmostEqual(w, min(0.01, f / 4 * 40 / 70), places=9)

    def test_all_positive_fraction_one(self):
        (w, _), = replay([0.01] * 30, [0.0])
        self.assertAlmostEqual(w, min(0.01, 0.25 * 0.5))

    def test_total_loss_in_history(self):
        h = [0.1] * 40 + [-1.0]
        (w, c), = replay(h, [0.1])
        self.assertTrue(0 <= w <= 0.01 and math.isfinite(c))

    def test_no_mutation_and_validation(self):
        h = [0.1] * 3
        replay(h, [0.1])
        self.assertEqual(h, [0.1] * 3)
        for bad in (float("nan"), float("inf"), -1.5):
            with self.assertRaises(ValueError):
                replay([], [bad])
            with self.assertRaises(ValueError):
                replay([bad], [])

    def test_empty(self):
        self.assertEqual(replay([], []), [])


if __name__ == "__main__":
    unittest.main()
