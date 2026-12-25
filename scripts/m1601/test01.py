import unittest
import numpy as np, pandas as pd
from aurum import signals, simulate, nights


def bars(path, half=0.):
    t = pd.date_range('2024-01-08', periods=len(path), freq='h'); a = np.array([v if isinstance(v, tuple) else (v,) * 4 for v in path], float)
    return pd.DataFrame({f'{k}_{s}': a[:, i] * (1 + (half if s == 'ask' else -half)) for i, k in enumerate('ohlc') for s in ('bid', 'ask')}, index=t)


class AurumTest(unittest.TestCase):
    def run_(self, path, side, **k):
        s = np.zeros(len(path)); s[0] = side
        z = simulate(bars(path, k.pop('half', 0.)), sig=s, **k); return z.iloc[0]

    def test_stop_goal_and_gap(self):
        r = self.run_([100, 100, (100, 100, 98, 99), 99], 1); self.assertEqual(r.reason, 'stop'); self.assertAlmostEqual(r.gross, -.015)
        r = self.run_([100, 100, 97, 97], 1); self.assertAlmostEqual(r.gross, -.03)
        r = self.run_([100, 100, (100, 100, 95, 96), 96], -1, hourly=False); self.assertEqual(r.reason, 'goal'); self.assertAlmostEqual(r.gross, .3 * .01 + .7 * .04)

    def test_hourly_management(self):
        r = self.run_([100, 100, 98.4, (100.5, 100.5, 100, 100)], -1)
        self.assertEqual(r.reason, 'break-even'); self.assertAlmostEqual(r.gross, .3 * .016 + .7 * -.005)

    def test_stop_first_when_both_are_touched(self):
        r = self.run_([100, 100, (100, 105, 98, 100), 100], 1); self.assertEqual(r.reason, 'stop')

    def test_spread_is_paid_twice(self):
        r = self.run_([100, 100, 97, 97], 1, half=1e-3); self.assertAlmostEqual(r.gross, 97 * .999 / (100 * 1.001) - 1)

    def test_sold_part_pays_no_more_financing(self):
        path = [100.] * 2 + [98.9] * 70 + [97., 95., 95.]            # Monday 00:00, part sold after two hours, goal two nights later
        r = self.run_(path, -1); self.assertTrue(r.partial); self.assertEqual(r.nights, 5)
        self.assertAlmostEqual(r.financing, .7 * 5 * (5.1 - 2.5) / 36000)

    def test_new_break_even_stop_in_the_same_bar(self):
        r = self.run_([100, 100, (100, 102, 99, 99), 98], 1, hourly=False)
        self.assertEqual(r.reason, 'break-even'); self.assertAlmostEqual(r.gross, .003)

    def test_rollover(self):
        T = pd.Timestamp
        self.assertEqual(nights(T('2024-01-09 12:00'), T('2024-01-10 12:00')), 1)
        self.assertEqual(nights(T('2024-01-10 12:00'), T('2024-01-11 12:00')), 3)
        self.assertEqual(nights(T('2024-01-12 23:00'), T('2024-01-15 12:00')), 0)

    def test_signal_uses_closed_bars_only(self):
        c = pd.Series(100 + np.cumsum(np.random.default_rng(1).normal(size=400))); a = signals(c)[0]
        d = c.copy(); d.iloc[300:] += 50; self.assertTrue((signals(d)[0].iloc[:300] == a.iloc[:300]).all())


if __name__ == '__main__':
    unittest.main()
