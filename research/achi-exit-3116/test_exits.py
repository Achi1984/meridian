import unittest
from exits import MODES, CASES, simulate, example


class ExitTests(unittest.TestCase):
    def test_fixed(self):
        for name in CASES:
            self.assertEqual(example(name, "fixed", 1).signal, 8)

    def test_next_open_gap(self):
        dynamic = example("gap", "dynamic", 1)
        self.assertEqual((dynamic.signal, dynamic.fill), (4, 90))
        self.assertLess(dynamic.net, -100)
        self.assertEqual(example("gap", "trailing", 1).fill, 92)

    def test_protection_can_miss_recovery(self):
        self.assertEqual(example("recovery", "dynamic", 1).fill, 112)
        self.assertEqual(example("recovery", "trailing", 1).fill, 122)

    def test_no_future_prices_in_signal(self):
        for last in (1, 500):
            r = simulate([100, 110, 108, 104] + [last]*5,
                         [110, 108, 107] + [last]*5, "dynamic")
            self.assertEqual((r.signal, r.fill), (3, 104))

    def test_equality_and_no_protection_before_threshold(self):
        for mode in ("trailing", "dynamic"):
            r = simulate([100]*9, [97, 95]+[96]*6, mode)
            self.assertEqual(r.signal, 2)

    def test_decimal_price_thresholds(self):
        r = simulate([1.10]*9, [1.21, 1.18]+[1.21]*6, "dynamic")
        self.assertEqual(r.signal, 2)
        r = simulate([1.10]*9, [1.21, 1.1858]+[1.21]*6, "dynamic")
        self.assertEqual(r.signal, 2)
        r = simulate([1.10]*9, [1.21, 1.18581]+[1.21]*6, "dynamic")
        self.assertEqual(r.signal, 8)

    def test_cost_identity(self):
        for name in CASES:
            for mode in MODES:
                base = example(name, mode, 1)
                high = example(name, mode, 2)
                self.assertEqual(base.signal, high.signal)
                self.assertLess(high.net, base.net)
                for rate, r in ((0.0025, base), (0.005, high)):
                    self.assertAlmostEqual(r.net, 1000 * (r.fill/100 * (1-rate)/(1+rate) - 1))
                    self.assertAlmostEqual(r.costs, 1000 * (1+r.fill/100) * rate/(1+rate))

    def test_invalid_inputs(self):
        for bad in (0, -1, float("nan"), float("inf")):
            with self.assertRaises(ValueError):
                simulate([100]*8+[bad], [100]*8, "fixed")
        with self.assertRaises(ValueError):
            simulate([100]*8, [100]*8, "fixed")
