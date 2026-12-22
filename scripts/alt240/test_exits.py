import unittest

from exits import MODES, atr14, evaluate
from study import settle


def fixture():
    return [dict(time=k*900000, open=100., high=100.1, low=99.9, close=100.)
            for k in range(31)]


class ExitTests(unittest.TestCase):
    def test_idle_and_missing(self):
        bars = fixture()
        rows = evaluate(bars, {}, 14, 30)
        self.assertEqual(tuple(rows), MODES)
        for r in rows.values():
            self.assertAlmostEqual(r['net'], -1.4)
            self.assertAlmostEqual(r['stress'], -2.8)
            self.assertFalse(r['early_exit'])
        for i,j in [(13, 30), (14, 14), (14, 31)]:
            with self.assertRaises(ValueError):
                evaluate(bars, {}, i, j)

    def test_protect_next_open_gap(self):
        bars = fixture()
        bars[14].update(high=105., close=102.)
        bars[15].update(open=102., high=102., close=100.7)
        bars[16].update(open=99., low=99.)
        rows = evaluate(bars, {}, 14, 30)
        for key in ('protect1', 'protect1.5'):
            self.assertAlmostEqual(rows[key]['net'], -11.393)
        for key in ('protect2', 'protect3', 'partial'):
            self.assertFalse(rows[key]['early_exit'])

    def test_partial_funding_both_legs(self):
        bars = fixture()
        bars[14].update(high=104., close=103.)
        bars[15].update(open=102., high=102.)
        rates = {bars[t]['time']: .001 for t in (14, 15, 16, 30)}
        row = evaluate(bars, rates, 14, 30)['partial']
        self.assertTrue(row['early_exit'])
        self.assertAlmostEqual(row['funding'], 2.02)
        self.assertAlmostEqual(row['cost'], 1.407)
        self.assertAlmostEqual(row['net'], 10-1.407-2.02)
        self.assertAlmostEqual(row['stress'], row['net'] - row['cost'])
        self.assertEqual(row['ref'], settle(bars, rates, 14, 30)['net'])

    def test_atr_gap_and_ratchet(self):
        bars = fixture()
        bars[14].update(high=103., low=102., open=102., close=103.)
        self.assertAlmostEqual(atr14(bars, 14), (13*.2+3)/14)
        bars[14].update(open=100., low=100.)
        bars[15].update(open=103., high=120., low=90., close=102.)
        bars[16].update(open=101., high=101.)
        result = evaluate(bars, {}, 14, 30)['atr']
        self.assertAlmostEqual(result['net'], 10-1.407)
        bars[29].update(high=200., close=200.)
        self.assertEqual(evaluate(bars, {}, 14, 30)['atr'], result)

    def test_fee_and_funding_before_arm(self):
        bars = fixture()
        bars[15].update(high=102.2, close=102.2)
        rates = {bars[15]['time']: .001}
        rows = evaluate(bars, rates, 14, 30)
        self.assertFalse(rows['partial']['early_exit'])
        self.assertFalse(rows['protect2']['early_exit'])
        self.assertTrue(rows['protect1.5']['early_exit'])
