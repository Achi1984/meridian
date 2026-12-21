import copy
import unittest

from variants import BAR, compare


class VariantTests(unittest.TestCase):
    def setUp(self):
        self.bars = [dict(time=i*BAR, low=100, high=100, open=100,
                          close=100, volume=1) for i in range(112)]
        self.btc = copy.deepcopy(self.bars)
        self.trigger(100)

    def trigger(self, i):
        self.bars[i-1].update(high=103, low=99, close=99, volume=2)

    def run_until(self, end=112, rates=None):
        return compare(self.bars, rates or {}, self.btc, 100, end)

    def test_grid_and_btc_boundary(self):
        m = self.run_until()
        self.assertEqual(len(m),48)
        self.assertEqual(m['all_60_plain']['n'],1)
        self.assertEqual(m['down_60_plain']['n'],0)
        self.btc[99].update(close=99,low=99)
        self.btc[100].update(close=90,low=90)
        self.assertEqual(self.run_until()['down_60_plain']['n'],1)
        self.btc[99].update(close=99.001)
        self.assertEqual(self.run_until()['down_60_plain']['n'],0)

    def test_horizon_and_open_exit(self):
        self.bars[104].update(open=102, high=115, low=90)
        m = self.run_until(105)
        for rule in ('plain','stop','half','half_stop'):
            r = m['all_60_'+rule]
            self.assertAlmostEqual(r['gross'],20)
            self.assertAlmostEqual(r['cost'],1.414)
            self.assertAlmostEqual(r['net'],18.586)
            self.assertAlmostEqual(r['stress'],17.172)
            self.assertEqual(r['stopped']+r['partial'],0)
        self.assertEqual(m['all_120_plain']['pending']['due'],108*BAR)
        self.assertEqual(m['all_120_plain']['n'],0)

    def test_funding_after_split_and_before_exit(self):
        self.bars[100]['high'] = 101
        m = self.run_until(rates={100*BAR:.03, 101*BAR:.001, 102*BAR:-.002})
        r = m['all_15_half']
        self.assertAlmostEqual(r['gross'],5)
        self.assertAlmostEqual(r['cost'],1.4035)
        self.assertAlmostEqual(r['funding'],.5)
        self.assertAlmostEqual(r['net'],3.0965)
        self.assertAlmostEqual(m['all_30_half']['funding'],-.5)
        self.assertAlmostEqual(m['all_15_plain']['funding'],1)

    def test_intrabar_stop_priority_and_gap(self):
        self.bars[100].update(high=102,low=98)
        r = self.run_until()['all_60_half_stop']
        self.assertEqual((r['gross'],r['partial'],r['stopped']),(-10,0,1))
        self.bars[100].update(high=100,low=100)
        self.bars[101].update(open=96,low=95)
        self.assertEqual(self.run_until()['all_60_stop']['gross'],-40)
        self.bars[101].update(open=102,high=103)
        r = self.run_until()['all_60_half_stop']
        self.assertEqual((r['gross'],r['partial'],r['stopped']),(0,1,1))

    def test_nonoverlap_and_reentry(self):
        self.trigger(102)
        self.trigger(104)
        m = self.run_until()
        self.assertEqual(m['all_30_plain']['n'],3)
        self.assertEqual(m['all_60_plain']['n'],2)
        self.assertEqual(m['all_120_plain']['n'],1)
        self.assertEqual(m['all_60_stop']['n'],3)

    def test_no_future_and_pending(self):
        self.bars[100]['high'] = 102
        m = self.run_until(101)
        p = m['all_45_half']['pending']
        self.assertEqual((p['at'],p['remaining'],p['gross']),(100*BAR,5,5))
        self.assertEqual(m['all_45_half']['net'],0)
        self.bars[101]['low'] = 1
        self.btc[102]['time'] = 0
        self.assertEqual(self.run_until(101),m)
        with self.assertRaises(ValueError):
            self.run_until()

    def test_validation(self):
        with self.assertRaises(ValueError):
            self.run_until(99)
        with self.assertRaises(ValueError):
            self.run_until(rates={101*BAR:float('nan')})
        self.bars[100]['open'] = float('inf')
        with self.assertRaises(ValueError):
            self.run_until()
