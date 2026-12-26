import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from reference import simulate  # noqa: E402

M = 900000


def bars(n, price=100.0):
    return [dict(time=k * M, open=price, high=price, low=price, close=price, volume=10.0)
            for k in range(n)]


def long_setup(n=130, exit_price=99.0):
    b = bars(n)
    b[99].update(high=103.0, open=102.0, close=101.0, low=100.0, volume=100.0)
    for k in range(116, n):
        b[k].update(open=exit_price)
    return b


def flags(n, v):
    return [v] * n


class T(unittest.TestCase):
    def test_long_profit_on_drop_and_fees(self):
        b = long_setup()
        r = simulate(b, {}, flags(130, 0.0), flags(130, 1.0), "long", 10)
        self.assertEqual(len(r), 1)
        en, ex, side, net = r[0]
        self.assertEqual((en, ex, side), (100 * M, 116 * M, 1))
        self.assertAlmostEqual(net, 10 * (99 - 100) - 2 * 1000 * 10 / 10000)

    def test_mode_filter(self):
        b = long_setup()
        self.assertEqual(simulate(b, {}, flags(130, 0.0), flags(130, 1.0), "short", 0), [])
        self.assertEqual(len(simulate(b, {}, flags(130, 0.0), flags(130, 1.0), "both", 0)), 1)

    def test_none_and_flows_exclude(self):
        b = long_setup()
        self.assertEqual(simulate(b, {}, None, flags(130, 1.0), "long", 0), [])
        sp = flags(130, 0.0); sp[99] = None
        self.assertEqual(simulate(b, {}, sp, flags(130, 1.0), "long", 0), [])
        self.assertEqual(simulate(b, {}, flags(130, 0.6), flags(130, 1.0), "long", 0), [])
        self.assertEqual(simulate(b, {}, flags(130, 0.0), flags(130, 0.5), "long", 0), [])

    def test_volume_threshold(self):
        b = long_setup()
        b[99]["volume"] = 14.9
        self.assertEqual(simulate(b, {}, flags(130, 0.0), flags(130, 1.0), "long", 0), [])
        b[99]["volume"] = 15.0
        self.assertEqual(len(simulate(b, {}, flags(130, 0.0), flags(130, 1.0), "long", 0)), 1)

    def test_short_side(self):
        b = bars(130)
        b[99].update(low=97.0, open=98.0, close=99.0, high=99.5, volume=100.0)
        for k in range(116, 130):
            b[k]["open"] = 99.0
        r = simulate(b, {}, flags(130, 1.0), flags(130, 0.0), "short", 0)
        self.assertEqual(len(r), 1)
        self.assertEqual(r[0][2], -1)
        self.assertAlmostEqual(r[0][3], 10.0)

    def test_funding_exclusive_entry_inclusive_exit(self):
        b = long_setup(exit_price=100.0)
        rates = {100 * M: 0.01, 108 * M: 0.001, 116 * M: 0.002}
        r = simulate(b, rates, flags(130, 0.0), flags(130, 1.0), "long", 0)
        # long zahlt: -1*10*100*(0.001+0.002)
        self.assertAlmostEqual(r[0][3], -3.0)

    def test_exit_must_exist(self):
        b = long_setup(n=116)
        self.assertEqual(simulate(b, {}, flags(116, 0.0), flags(116, 1.0), "long", 0), [])

    def test_single_slot_and_immediate_reentry(self):
        b = long_setup(n=140)
        b[115].update(high=103.0, open=102.0, close=101.0, low=100.0, volume=100.0)
        r = simulate(b, {}, flags(140, 0.0), flags(140, 1.0), "long", 0)
        self.assertEqual([(x[0], x[1]) for x in r], [(100 * M, 116 * M), (116 * M, 132 * M)])

    def test_balance_caps_notional(self):
        b = long_setup(exit_price=50.0)  # long verliert 500 bei Nominal 1000
        r = simulate(b, {}, flags(130, 0.0), flags(130, 1.0), "long", 0)
        self.assertAlmostEqual(r[0][3], -500.0)


if __name__ == "__main__":
    unittest.main()
