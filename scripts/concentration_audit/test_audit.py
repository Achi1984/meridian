import random
import unittest

import audit as a


class TopK(unittest.TestCase):
    def test_lottery_series_is_concentrated(self):
        w = [-1.0] * 45 + [30.0] * 5
        s = a.top_k_stress(w, 5)
        self.assertAlmostEqual(s["share_top_k"], 1.0)
        self.assertLess(s["mean_ex_top_k"], 0)
        self.assertGreater(s["mean_all"], 0)

    def test_steady_series_not_concentrated(self):
        w = [1.0] * 50
        s = a.top_k_stress(w, 5)
        self.assertAlmostEqual(s["share_top_k"], 0.1)
        self.assertAlmostEqual(s["mean_ex_top_k"], 1.0)

    def test_gaps_are_not_zero_weeks(self):
        w = [1.0, None, 1.0, None, 1.0]
        self.assertAlmostEqual(a.coverage(w), 0.6)
        self.assertAlmostEqual(a.top_k_stress(w, 1)["mean_all"], 1.0)

    def test_empty_and_all_negative(self):
        self.assertIsNone(a.top_k_stress([None, None])["mean_all"])
        self.assertIsNone(a.top_k_stress([-1.0] * 10)["share_top_k"])

    def test_cost_stress_flips_sign(self):
        w = [0.5] * 20
        self.assertGreater(a.top_k_stress(w, 1, 0.0)["mean_all"], 0)
        self.assertLess(a.top_k_stress(w, 1, 0.6)["mean_all"], 0)


class Bootstrap(unittest.TestCase):
    def test_deterministic_with_seed(self):
        w = [random.Random(1).gauss(0.2, 1) for _ in range(60)]
        a1 = a.circular_block_bootstrap(w, n_boot=500)
        a2 = a.circular_block_bootstrap(w, n_boot=500)
        self.assertEqual(a1, a2)

    def test_zero_edge_noise_straddles_zero(self):
        rng = random.Random(7)
        w = [rng.gauss(0, 1) for _ in range(104)]
        ci = a.circular_block_bootstrap(w, n_boot=2000)
        self.assertLess(ci["lo"], 0)
        self.assertGreater(ci["hi"], 0)

    def test_real_edge_has_positive_lower_bound(self):
        rng = random.Random(8)
        w = [rng.gauss(1.0, 0.5) for _ in range(104)]
        self.assertGreater(a.circular_block_bootstrap(w, n_boot=2000)["lo"], 0)

    def test_block_wider_than_iid_for_autocorrelated(self):
        rng = random.Random(3)
        w, x = [], 0.0
        for _ in range(200):
            x = 0.9 * x + rng.gauss(0, 1)
            w.append(x)
        wide = a.circular_block_bootstrap(w, block=8, n_boot=3000)
        iid = a.circular_block_bootstrap(w, block=1, n_boot=3000)
        self.assertGreater(wide["hi"] - wide["lo"], iid["hi"] - iid["lo"])

    def test_gaps_tolerated_and_all_gap_returns_none(self):
        w = [1.0, None, None, 1.0, 1.0, None] * 10
        ci = a.circular_block_bootstrap(w, n_boot=300)
        self.assertAlmostEqual(ci["lo"], 1.0)
        self.assertIsNone(a.circular_block_bootstrap([None] * 5))


class Overlap(unittest.TestCase):
    def test_total_preserved_and_no_double_count(self):
        trades = [(0, 3, 8.0), (2, 5, 4.0)]
        w = a.weekly_from_trades(trades, 6)
        self.assertAlmostEqual(sum(w), 12.0)
        self.assertAlmostEqual(w[2], 2.0 + 1.0)

    def test_one_long_trade_looks_diverse_weekly_but_not_per_trade(self):
        trades = [(0, 49, 100.0)] + [(i, i, -0.5) for i in range(0, 50, 5)]
        w = a.weekly_from_trades(trades, 50)
        self.assertLess(a.top_k_stress(w, 5)["share_top_k"], 0.2)
        self.assertAlmostEqual(a.top_trades_share(trades, 1), 1.0)

    def test_overlap_makes_weeks_dependent_so_block_beats_iid(self):
        trades = [(i, i + 7, (10.0 if i % 16 == 0 else -2.0)) for i in range(0, 96, 4)]
        w = a.weekly_from_trades(trades, 104)
        b = a.circular_block_bootstrap(w, block=8, n_boot=2000)
        i = a.circular_block_bootstrap(w, block=1, n_boot=2000)
        self.assertGreater(b["hi"] - b["lo"], i["hi"] - i["lo"])


class Robust(unittest.TestCase):
    def test_lottery_fails_steady_passes(self):
        lot = [-1.0] * 45 + [30.0] * 5
        self.assertFalse(a.robust([lot[:25], lot[25:]], 0.1))
        rng = random.Random(5)
        st = [rng.gauss(1.0, 0.4) for _ in range(104)]
        self.assertTrue(a.robust([st[:52], st[52:]], 0.1))

    def test_one_block_negative_fails(self):
        rng = random.Random(6)
        good = [rng.gauss(1.0, 0.4) for _ in range(52)]
        bad = [rng.gauss(-0.2, 0.4) for _ in range(52)]
        self.assertFalse(a.robust([good, bad], 0.1))


if __name__ == "__main__":
    unittest.main()
