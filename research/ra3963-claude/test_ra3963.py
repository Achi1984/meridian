import unittest, ra3963 as r

class T(unittest.TestCase):
    def test_start_fee_exact(self):
        t, fee = r._start(1000.0, [1.0], 0.0007)
        self.assertAlmostEqual(t[0], 1000 - fee); self.assertAlmostEqual(fee, 0.0007 * t[0])

    def test_rebalance_fee_definition(self):
        h = [700.0, 300.0]; w = [0.5, 0.5]
        t, fee = r.rebalance(h, w, 0.0021)
        self.assertAlmostEqual(fee, 0.0021 * sum(abs(a - b) for a, b in zip(t, h)), places=9)
        self.assertAlmostEqual(sum(t) + fee, 1000.0, places=9)

    def test_flat_single_leg(self):
        n, dd, c = r.run([(0.0,)] * 21, [1.0], 0.0007)
        v = 1000 / 1.0007  # Start
        self.assertAlmostEqual(n, v * (1 - 0.0007), places=6)
        self.assertLess(dd, 0); self.assertAlmostEqual(c[0], 1000.0)

    def test_pair_drift_costs(self):
        n, dd, _ = r.run([(0.1, -0.1)] * 2, [.5, .5], 0.0)
        # ohne Kosten: Woche1 500/500 -> 550/450, Rebalance 500/500 -> 550/450 -> 1000
        self.assertAlmostEqual(n, 1000.0)
        self.assertAlmostEqual(dd, 0.0)

    def test_dd_includes_sale(self):
        n, dd, c = r.run([(0.0,)], [1.0], 0.01)
        self.assertAlmostEqual(dd, c[-1] / 1000 - 1)

    def test_no_cost_growth(self):
        n, _, _ = r.run([(0.01,)] * 3, [1.0], 0.0)
        self.assertAlmostEqual(n, 1000 * 1.01 ** 3)

    def test_panel_complete(self):
        try: p = r.load()
        except FileNotFoundError: self.skipTest('Daten fehlen')
        self.assertEqual(len(p[7]), 141); self.assertEqual(len(p[21]), 141)

if __name__ == '__main__': unittest.main()
