import unittest
import numpy as np, pandas as pd
from engine80 import apply_funding, Event, simulate, thirds, account


def event(opens, side=-1, day='2025-01-01', fund=None, coin='X'):
    a = np.repeat(np.asarray(opens, float)[:, None], 4, axis=1)
    f = np.zeros(len(a)) if fund is None else np.asarray(fund, float)
    return Event(coin, day, 30, side, 120, a, f, 1., extra=dict(exit=a[120, 0], core=True))


class EngineTest(unittest.TestCase):
    def test_expiry_costs_and_funding(self):
        o = [100.] * 121; o[120] = 90.
        f = np.zeros(121); f[8] = .001
        r = simulate(event(o, fund=f), 7, 0)
        self.assertAlmostEqual(r['net'], .1 + .001 - .0007 * 1.9)
        r = simulate(event([100.] * 120 + [95.], side=1, fund=f), 7, 0)
        self.assertAlmostEqual(r['net'], -.05 - .001 - .0007 * 1.95)

    def test_stop_is_net_cap_and_gap_is_worse(self):
        e = event([100.] * 121)
        e.ohlc[5, 1] = 130.
        self.assertAlmostEqual(simulate(e, 7, 0)['net'], -.10)
        e = event([100.] * 5 + [130.] * 116)
        r = simulate(e, 7, 0)
        self.assertEqual((r['reason'], r['hour']), ('stop', 5))
        self.assertLess(r['net'], -.30)

    def test_missing_settlement_is_not_zero(self):
        f = np.zeros(169)
        apply_funding(f, [[h, 8, .001, 100.] for h in range(0, 169, 8) if h != 144], 100., np.full(169, 100.))
        self.assertTrue(np.isnan(f[144])); self.assertAlmostEqual(f[136], .001)
        self.assertTrue(np.isfinite(f[:121]).all())

    def test_cadence_switch_and_missing_mark(self):
        f = np.zeros(141)
        rates = [[h, 8, .001, 100.] for h in range(0, 129, 8)] + [[h, 4, .001, None] for h in range(132, 141, 4)]
        apply_funding(f, rates, 100., np.full(141, 110.))
        self.assertTrue(np.isfinite(f).all()); self.assertAlmostEqual(f[132], .0011)

    def test_thirds_fill_next_open(self):
        o = [100.] + [90.] + [80.] + [70.] * 118
        r = thirds(event(o), 0, 0)
        self.assertEqual(r['parts'], 2)
        self.assertAlmostEqual(r['net'], (.2 + .3 + .3) / 3)

    def test_account_slots(self):
        flat = [100.] * 121
        items = [(event(flat, coin=str(i)), simulate(event(flat, coin=str(i)), 7, 0), 1.) for i in range(6)]
        z, _ = account(items, 7)
        self.assertEqual(len(z), 4)

    def test_ledgers(self):
        for n in ('70', '71', '73', '76A', '76B', '77', '78'):
            z = pd.read_csv(f'ledger_{n}.csv')
            self.assertLess(z.day.max(), '2026-11-26'); self.assertLessEqual(z.slots.max(), 4)
            np.testing.assert_allclose(z.net, z.price + z.credit - z.fees, atol=3e-8)


if __name__ == '__main__':
    unittest.main()
