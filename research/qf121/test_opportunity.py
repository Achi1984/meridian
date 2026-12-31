import unittest

from opportunity import MIN, evaluate

T = 2 * MIN
TRADE = dict(arm='WLD', side=1, entry=100, exit_known=T + 15 * MIN)


def sample(t, bid):
    book = dict(request=t, asof=t+1, received=t+2,
                asks={'levels': [[str(bid+i+1), '1'] for i in range(20)]},
                bids={'levels': [[str(bid-i), '1'] for i in range(20)]})
    return dict(schema=1, ms=t//MIN*MIN, start=t,
                obs={'WLD:book': book, 'ALGO:book': book})


class Opportunity(unittest.TestCase):
    def test_fixed_targets_and_sign(self):
        rows = [sample(T+m*MIN+1, p) for m, p in ((0, 95), (15, 110), (30, 90), (60, 99))]
        out = evaluate(rows, TRADE, 199, T, T+62*MIN)
        self.assertEqual(set(out), {'journal', '15m', '30m', '60m'})
        self.assertEqual(out['journal'], out['15m'])
        for mode in ('strict', 'diagnostic'):
            q = out['15m'][mode]
            self.assertAlmostEqual(q['early_net'], -5.156)
            self.assertAlmostEqual(q['late_net'], 9.832)
            self.assertAlmostEqual(q['missed_profit'], 9.832)
            self.assertAlmostEqual(q['late_minus_early'], -q['net_delta'])
            self.assertEqual(q['loss_avoided'], 0)
            self.assertIsNone(q['early']['fill'])
            self.assertAlmostEqual(out['30m'][mode]['loss_avoided'], 4.996)
            self.assertEqual(out['60m'][mode]['missed_profit'], 0)

    def test_short_and_algo(self):
        rows = [sample(T+1, 95), sample(T+15*MIN+1, 110)]
        short = evaluate(rows, dict(TRADE, side=-1), 100, T, T+17*MIN)['journal']['strict']
        self.assertAlmostEqual(short['early_net'], 4-196*.0008)
        self.assertAlmostEqual(short['loss_avoided'], 11+211*.0008)
        algo = dict(TRADE, arm='ALGO-120')
        self.assertEqual(evaluate(rows, algo, 999, T, T+17*MIN)['15m']['strict']['status'],
                         'no_reserved_lot')
        long = evaluate(rows, algo, 1000, T, T+17*MIN)['15m']['strict']
        self.assertAlmostEqual(long['late_net'], 100-2100*.0007)

    def test_cutoffs(self):
        rows = [sample(T+1, 99), sample(T+15*MIN+1, 110)]
        out = evaluate(rows, TRADE, 100, T, T+16*MIN-1)
        self.assertEqual(out['journal']['strict']['status'], 'pending')
        out = evaluate(rows, TRADE, 100, T, T+16*MIN)
        self.assertEqual(out['15m']['strict']['status'], 'paired')
        self.assertEqual(out['15m']['diagnostic']['status'], 'pending')
        self.assertIsNone(out['30m']['strict']['late_minus_early'])
        self.assertEqual(out['15m']['diagnostic']['late'], {})
        out = evaluate(rows, dict(TRADE, exit_known=None), 100, T, T+16*MIN+1)
        self.assertEqual(out['journal']['strict']['status'], 'pending')
        self.assertEqual(out['15m']['diagnostic']['status'], 'paired')

    def test_unavailable(self):
        out = evaluate([], dict(TRADE, exit_known=T), 100, T, T+20*MIN)
        self.assertEqual(out['journal']['strict']['status'], 'not_early')
        self.assertEqual(out['15m']['strict']['status'], 'unavailable')
        self.assertIsNone(out['15m']['strict']['missed_profit'])
