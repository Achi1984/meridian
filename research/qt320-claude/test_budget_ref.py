import math
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import budget_ref as b


class BudgetRef(unittest.TestCase):
    def test_no_history_no_weight(self):
        self.assertEqual(b.evaluate([], [0.1, -0.5]), 1000.0)

    def test_short_history_zero_weight(self):
        self.assertEqual(b.evaluate([0.01] * 29, [0.5]), 1000.0)

    def test_nonpositive_mean_zero_weight(self):
        self.assertEqual(b.weight([0.01, -0.01] * 15), 0.0)
        self.assertEqual(b.weight([-0.01] * 40), 0.0)

    def test_all_positive_fraction_is_one_and_cap(self):
        h = [0.01] * 30
        self.assertEqual(b.optimal_fraction(h), 1.0)
        self.assertEqual(b.weight(h), min(0.01, 0.25 * 0.5))

    def test_fraction_matches_known_optimum(self):
        # +0.5 / -0.25 je zur Hälfte: g'(f)=0.5*(.5/(1+.5f)) - 0.5*(.25/(1-.25f))
        h = [0.5, -0.25] * 20
        f = b.optimal_fraction(h)
        self.assertAlmostEqual(f, 1.0, places=9)  # Optimum ueber 1, geklemmt
        h = [0.3, -0.25] * 20
        f = b.optimal_fraction(h)
        self.assertLess(abs(b._slope(h, f)), 1e-9)
        self.assertTrue(0 < f < 1)

    def test_total_loss_observation(self):
        h = [0.1] * 29 + [-1.0]
        f = b.optimal_fraction(h)
        self.assertTrue(0 <= f < 1)
        self.assertTrue(math.isfinite(b.evaluate(h, [-1.0])))

    def test_weight_uses_only_past_and_appends_even_at_zero(self):
        h = [0.02] * 29
        # erste Rendite: Gewicht 0 (n=29), danach n=30 -> Gewicht > 0
        got = b.evaluate(h, [0.3, 0.1])
        w = b.weight(h + [0.3])
        self.assertGreater(w, 0)
        self.assertAlmostEqual(got, 1000.0 * (1 + w * 0.1), places=9)

    def test_no_mutation(self):
        h, r = [0.01] * 35, [0.02, -0.01]
        h0, r0 = list(h), list(r)
        b.evaluate(h, r)
        self.assertEqual(h, h0)
        self.assertEqual(r, r0)

    def test_returns_float(self):
        self.assertIsInstance(b.evaluate([], []), float)

    def test_invalid_input(self):
        for bad in (-1.5, float("nan"), float("inf")):
            with self.assertRaises(ValueError):
                b.evaluate([], [bad])
            with self.assertRaises(ValueError):
                b.evaluate([bad], [])


if __name__ == "__main__":
    unittest.main()
