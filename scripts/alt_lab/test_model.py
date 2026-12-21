import unittest

from night import BAR, DAY, replay
from model import VARIANTS, allowed, compare, legs, passive


class ModelTest(unittest.TestCase):
    def setUp(self):
        self.btc = [dict(time=i*BAR, open=100, high=100, low=100, close=100, volume=10)
                    for i in range(5760)]
        self.bars = [b.copy() for b in self.btc]
        self.rates = {i*DAY//3: .001 for i in range(180)}
        self.btc[123].update(close=102, high=102)
        self.bars[123].update(high=100.25, close=100.25)
        self.bars[124].update(open=100.3, high=100.4)
        self.bars[200].update(high=105, close=103, volume=30)
        self.bars[350].update(high=104, low=98, close=99, volume=20)

    def test_exact_baseline(self):
        rows = compare(self.btc,self.bars,self.rates,.1)
        baseline = [(r['idea'],r['i'],r['net'],r['stress']) for r in rows
                    if r['variant']=='taker-fixed-raw']
        previous = [(r['strategy'],r['i'],r['net'],r['stress']) for r in
                    replay(self.btc,self.bars,self.rates,8)]
        self.assertEqual(previous, baseline)
        self.assertEqual(len(VARIANTS),12)
        self.assertEqual({r['variant'] for r in rows if r['i']==124},set(VARIANTS))
        maker = next(r for r in rows if r['variant']=='maker-fixed-raw' and r['i']==124)
        self.assertAlmostEqual(maker['cost'],.2 + 70/100.2)
        self.assertAlmostEqual(maker['funding'],100/100.2)

    def test_passive(self):
        b = dict(open=100,low=99,high=101)
        for side in (-1,1):
            self.assertIsNone(passive(100,b,side,.1))
            self.assertIsNone(passive(100-side,b,side,.1))
            self.assertIsNone(passive(100+side,b,side,.1))
            self.assertEqual(passive(100-.03*side,b,side,.1),100-.1*side)

    def test_closed_filter(self):
        self.assertTrue(allowed(self.btc[:124],self.bars[:124],124,1))
        self.bars[123]['volume'] = 9
        self.assertFalse(allowed(self.btc,self.bars,124,1))

    def test_short_trailing_gap(self):
        bars = self.bars
        bars[0]['close']=98
        bars[1].update(open=98,high=98.1,close=97)
        bars[2].update(open=99,high=101,close=100)
        self.assertEqual(list(legs(bars,0,-1,100,'staged')),
                         [(1,98,.5,False),(2,99,.5,True)])

    def test_dynamic(self):
        bars = self.bars
        self.assertEqual(next(legs(bars,0,1,100,'dynamic'))[0],8)
        bars[1]['close']=99
        self.assertEqual(next(legs(bars,0,1,100,'dynamic'))[0],2)

    def test_split(self):
        self.btc[4027].update(close=102,high=102)
        rows = compare(self.btc,self.bars,self.rates,.1)
        self.assertFalse(any(r['i']<4032<=r['end'] for r in rows))

    def test_missing_funding(self):
        self.rates.pop(0)
        with self.assertRaises(ValueError):
            compare(self.btc,self.bars,self.rates,.1)
