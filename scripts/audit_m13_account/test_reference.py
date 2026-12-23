import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import reference as r  # noqa: E402


class Nominal(unittest.TestCase):
    def test_uncapped(self):
        # s=0.10, c=0.001: Nenner 0.10+0.001*2.1=0.1021; 5/0.1021
        self.assertAlmostEqual(r.short_nominal(1000, 0.10, 0.001), 5 / 0.1021)

    def test_cap(self):
        self.assertEqual(r.short_nominal(1000, 0.02, 0.0), 100.0)  # 250 -> 100

    def test_exact_cap_boundary(self):
        # 5/s = 100 bei s=0.05, c=0
        self.assertAlmostEqual(r.short_nominal(1000, 0.05, 0.0), 100.0)

    def test_smaller_equity_shrinks(self):
        self.assertAlmostEqual(r.short_nominal(500, 0.10, 0.0), 25.0)

    def test_invalid(self):
        for args in [(0, .1, .001), (1000, 0, .001), (1000, .1, -1)]:
            with self.assertRaises(ValueError):
                r.short_nominal(*args)


class Net(unittest.TestCase):
    def test_gain(self):
        # E=100, A=90, c=0.001: 1-0.9-0.001*1.9 = 0.0981; N=50 -> 4.905
        self.assertAlmostEqual(r.short_net(50, 100, 90, 0.001), 4.905)

    def test_loss_at_stop(self):
        # A=110: 1-1.1-0.001*2.1 = -0.1021; N=50 -> -5.105
        self.assertAlmostEqual(r.short_net(50, 100, 110, 0.001), -5.105)

    def test_funding(self):
        # Funding 0.0001*95 + (-0.0002)*105 = 0.0095-0.021 -> /100
        base = r.short_net(50, 100, 100, 0.0)
        self.assertAlmostEqual(base, 0.0)
        got = r.short_net(50, 100, 100, 0.0, [(0.0001, 95), (-0.0002, 105)])
        self.assertAlmostEqual(got, 50 * (0.0001 * 0.95 - 0.0002 * 1.05))

    def test_costs_only(self):
        self.assertAlmostEqual(r.short_net(100, 100, 100, 0.002), -0.4)

    def test_invalid(self):
        with self.assertRaises(ValueError):
            r.short_net(10, 0, 1, 0.0)


class Margin(unittest.TestCase):
    def test_initial(self):
        self.assertEqual(r.initial_margin(80), 40)

    def test_maintenance_scales_with_mark(self):
        self.assertAlmostEqual(r.maintenance_margin(80, 100, 100), 4.0)
        self.assertAlmostEqual(r.maintenance_margin(80, 100, 125), 5.0)
        self.assertAlmostEqual(r.maintenance_margin(80, 100, 50), 2.0)


class DailyLimit(unittest.TestCase):
    def test_below(self):
        self.assertFalse(r.daily_limit_hit(1000, 970.01))

    def test_equal_triggers(self):
        self.assertTrue(r.daily_limit_hit(1000, 970.0))
        self.assertTrue(r.daily_limit_hit(800, 776.0))

    def test_above(self):
        self.assertTrue(r.daily_limit_hit(1000, 900))

    def test_gain(self):
        self.assertFalse(r.daily_limit_hit(1000, 1100))

    def test_invalid(self):
        with self.assertRaises(ValueError):
            r.daily_limit_hit(0, 0)


if __name__ == "__main__":
    unittest.main()
