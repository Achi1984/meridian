import unittest

from phase import INDICES, phase_exit, regime
from exits import CASES, example


class PhaseTests(unittest.TestCase):
    def test_bounds_and_warmup(self):
        for value, label in ((99, "bear"), (100, "sideways"), (101, "bull")):
            path = (100, 100, value) + (100,) * 5
            self.assertEqual(regime(path, 3), "unknown")
            self.assertEqual(regime(path, 4), label)

    def test_unknown_or_broken(self):
        for bad in (None, float("nan"), 0, True, float("inf"), -2):
            self.assertEqual(regime((100, bad, 80) + (100,) * 5, 4), "unknown")
        with self.assertRaises(ValueError):
            phase_exit("gap", (), 1)
        with self.assertRaises(ValueError):
            phase_exit("gap", INDICES["flat"], 3)

    def test_lag_and_execution_gap(self):
        for future in (None, 1, 200):
            path = (101, 100, 99) + (future,) * 5
            r = phase_exit("gap", path, 2)
            self.assertEqual((r.signal, r.fill), (4, 90))
        late = INDICES["late_drop"]
        self.assertEqual(regime(late, 4), "bull")
        self.assertEqual(regime(late, 5), "bear")
        self.assertEqual(phase_exit("reversal", late, 2).signal, 5)

    def test_no_tightening_without_bear(self):
        for key in ("missing", "up", "flat"):
            for name in CASES:
                for stress in (1, 2):
                    a = phase_exit(name, INDICES[key], stress)
                    b = example(name, "trailing", stress)
                    self.assertEqual((a.signal, a.fill), (b.signal, b.fill))
                    self.assertAlmostEqual(a.net, b.net)

    def test_all_costs_and_execution(self):
        for path in INDICES.values():
            for name, (closes, overrides) in CASES.items():
                lo, hi = [phase_exit(name, path, s) for s in (1, 2)]
                self.assertEqual(lo.signal, hi.signal)
                self.assertGreater(lo.net, hi.net)
                for r, rate in ((lo, .0025), (hi, .005)):
                    self.assertEqual(r.fill, overrides.get(r.signal, closes[r.signal-1]))
                    self.assertAlmostEqual(r.net, 10*r.fill*(1-rate)/(1+rate)-1000)
                    self.assertAlmostEqual(r.costs, 10*(100+r.fill)*rate/(1+rate))
