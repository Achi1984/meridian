import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from reference import plan  # noqa: E402

P = [None] + [2.0] * 7200       # prices[i]
V = [1000.0] * 7200             # volumes[i-1]


class PlanTest(unittest.TestCase):
    def test_instant_only_end(self):
        self.assertEqual(plan(10, 100, None, P, V, "instant"), [(100, 10)])

    def test_partial_then_end(self):
        r = plan(10, 100, 50, P, V, "instant")
        self.assertEqual(r, [(50, 5), (100, 5)])

    def test_partial_noop_when_small(self):
        r = plan(10, 100, 50, P, V, "instant")
        self.assertEqual(sum(q for _, q in r), 10)
        self.assertEqual(plan(10, 7200, 7000, P, V, "instant")[0], (7000, 5))

    def test_liquid(self):
        r = plan(100, 7200, None, P, V, "liquid")
        self.assertEqual([m for m, _ in r], [7195, 7196, 7197, 7198, 7199, 7200])
        for _, q in r[:5]:
            self.assertAlmostEqual(q, 5.0)  # 1% von 1000 / 2
        self.assertAlmostEqual(r[-1][1], 75.0)

    def test_liquid_skips_missing_and_caps(self):
        v = list(V)
        v[7194] = None
        v[7195] = 0
        v[7196] = 1e9
        r = dict(plan(10, 7200, None, P, v, "liquid"))
        self.assertNotIn(7195, r)
        self.assertNotIn(7196, r)
        self.assertAlmostEqual(r[7197], 10)
        self.assertNotIn(7200, r)

    def test_equal(self):
        r = plan(12, 7200, None, P, V, "equal")
        self.assertAlmostEqual(r[0][1], 12 / 5)
        self.assertEqual([m for m, _ in r], [7196, 7197, 7198, 7199, 7200])
        for _, q in r:
            self.assertAlmostEqual(q, 12 / 5)

    def test_partial_before_staging(self):
        r = dict(plan(10, 7200, 7196, P, V, "equal"))
        self.assertAlmostEqual(r[7196], 5 + 5 / 5)

    def test_early_end(self):
        r = plan(10, 7197, None, P, V, "equal")
        self.assertEqual(r[-1][0], 7197)
        self.assertAlmostEqual(sum(q for _, q in r), 10)

    def test_one_row_per_minute_positive(self):
        r = plan(10, 7200, 7199, P, V, "liquid")
        mins = [m for m, _ in r]
        self.assertEqual(len(mins), len(set(mins)))
        self.assertTrue(all(q > 0 for _, q in r))
        self.assertAlmostEqual(sum(q for _, q in r), 10)


if __name__ == "__main__":
    unittest.main()
