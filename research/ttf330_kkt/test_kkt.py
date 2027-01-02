import math
import unittest

import kkt


class KktTest(unittest.TestCase):
    def test_single_asset_interior_optimum(self):
        # r = +0.5 / -0.5 gleich oft: f = 0.5*(log(1+.5w)+log(1-.5w)), Optimum w=0 -> aber <=1
        r = [[0.5], [-0.25]]
        # g(w)=0.5*(0.5/(1+.5w) - 0.25/(1-.25w)) = 0 -> 0.5(1-.25w)=0.25(1+.5w) -> w=1
        res = kkt.check_kkt(r, [1.0])
        self.assertTrue(res["ok"], res)  # am Rand, g=0=lam
        self.assertAlmostEqual(res["lam"], 0.0, places=9)

    def test_interior_with_slack(self):
        r = [[0.2], [-0.1], [0.1], [-0.1]]
        # Optimum per Bisektion
        lo, hi = 0.0, 1.0
        for _ in range(200):
            mid = (lo + hi) / 2
            if kkt.gradient(r, [mid])[0] > 0:
                lo = mid
            else:
                hi = mid
        w = (lo + hi) / 2
        if w < 0.999:
            self.assertTrue(kkt.check_kkt(r, [w], tol=1e-9)["ok"])
            self.assertFalse(kkt.check_kkt(r, [w * 0.5])["ok"])

    def test_binding_sum_and_zero_weight(self):
        r = [[0.3, -0.2], [0.2, -0.1], [0.4, -0.3]]
        res = kkt.check_kkt(r, [1.0, 0.0])
        self.assertTrue(res["ok"], res)
        self.assertGreater(res["lam"], 0)

    def test_zero_weight_with_better_gradient_fails(self):
        r = [[-0.2, 0.3], [-0.1, 0.2]]
        res = kkt.check_kkt(r, [1.0, 0.0])
        self.assertFalse(res["ok"])
        self.assertIn("inaktiv_1", res["verletzungen"])

    def test_two_active_equal_gradient(self):
        r = [[0.1, 0.1], [-0.05, -0.05]]
        res = kkt.check_kkt(r, [0.3, 0.3])
        self.assertFalse(res["ok"])  # Summe < 1, Gradient > 0

    def test_infeasible(self):
        r = [[0.1]]
        self.assertFalse(kkt.check_kkt(r, [-0.1])["ok"])
        self.assertFalse(kkt.check_kkt(r, [1.5])["ok"])

    def test_growth_ruin(self):
        self.assertEqual(kkt.growth([[-1.5]], [1.0]), -math.inf)
        self.assertAlmostEqual(kkt.growth([[0.0]], [1.0]), 0.0)

    def test_gradient_matches_finite_difference(self):
        r = [[0.05, -0.02], [-0.03, 0.04], [0.01, 0.02]]
        w = [0.3, 0.4]
        g = kkt.gradient(r, w)
        h = 1e-6
        for i in range(2):
            wp = list(w); wp[i] += h
            wm = list(w); wm[i] -= h
            fd = (kkt.growth(r, wp) - kkt.growth(r, wm)) / (2 * h)
            self.assertAlmostEqual(g[i], fd, places=6)

    def test_invalid_input(self):
        with self.assertRaises(ValueError):
            kkt.check_kkt([], [1.0])
        with self.assertRaises(ValueError):
            kkt.check_kkt([[0.1, 0.2]], [1.0])
        with self.assertRaises(ValueError):
            kkt.check_kkt([[float("nan")]], [0.5])


if __name__ == "__main__":
    unittest.main()
