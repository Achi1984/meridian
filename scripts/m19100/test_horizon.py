import unittest

from horizon import analyze, LOCK, M
from test_execution import ledger, sample, T


def scenario():
    st, data = ledger(), sample()
    p = dict(signal=T, due=420, entry=T+5*M, exit=T+420*M+1000, ask=1.,
             bid=1.02, qty=900, fees=1.2726, funding=-.9, net=15.8274)
    st['accounts']['Adaptive']['trades'].append(p)
    data[T+420*M]['bars']['opens'][0] = 1.03
    return st, data, p


class Horizon(unittest.TestCase):
    def test_change(self):
        st, data, _ = scenario()
        r = analyze(st, data, st['last'])
        a = r['Adaptive']
        self.assertAlmostEqual(a['exit_totals']['horizon_usdt'], 27)
        self.assertAlmostEqual(a['exit_totals']['execution_residual_usdt'], -9)
        self.assertAlmostEqual(a['delta_usdt'], 18.2274)
        self.assertIsNone(r['Control']['exit_totals'])
        self.assertEqual(r['OI']['split_pairs'], 0)

    def test_same(self):
        st, data, p = scenario()
        p.update(due=300, exit=T+301*M)
        self.assertEqual(analyze(st, data, st['last'])['Adaptive']['exit_totals']['horizon_usdt'], 0)

    def test_gaps(self):
        st, data, _ = scenario()
        for opens, reason in ((None, 'missing_window'), ([None]*7, 'no_volume')):
            data[T+420*M]['bars']['opens'] = opens
            a = analyze(st, data, st['last'])['Adaptive']
            self.assertEqual(a['rows'][0]['exit_detail']['status'], reason)
            self.assertIsNone(a['exit_totals'])
            self.assertEqual(a['pairs'], 1)

    def test_later_open(self):
        st, data, _ = scenario()
        data[T+420*M]['bars']['opens'][0] = None
        a = analyze(st, data, st['last'])['Adaptive']
        self.assertTrue(a['rows'][0]['exit_detail']['benchmark_after_fill'])

    def test_invalid(self):
        st, data, p = scenario()
        for now in (LOCK, st['last']-1):
            with self.assertRaises(ValueError):
                analyze(st, data, now)
        p['exit'] = LOCK
        with self.assertRaises(ValueError):
            analyze(st, data, st['last'])

    def test_duplicate(self):
        st, data, p = scenario()
        st['accounts']['Adaptive']['trades'].append(p)
        with self.assertRaises(ValueError):
            analyze(st, data, st['last'])

    def test_pending_window(self):
        st, data, p = scenario()
        st['last'] = p['exit']
        a = analyze(st, {k:v for k,v in data.items() if k<=p['exit']}, p['exit'])['Adaptive']
        self.assertEqual(a['rows'][0]['exit_detail']['status'], 'pending_window')
        self.assertIsNone(a['exit_totals'])
