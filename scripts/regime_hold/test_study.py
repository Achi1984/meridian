import unittest
from study import allocations,rebalance,checked,replay


class Tests(unittest.TestCase):
    def setUp(self):
        self.b = [('2017-01-01',100,100)]*202

    def test_timing(self):
        b = self.b + [('2018',90,90)]*4 + [('2018',110,110)]*4
        self.assertEqual(allocations(b)[202:],[1,1,1,.25,.25,.25,.25,1])
        self.assertEqual(allocations(b[:206]),allocations(b)[:206])

    def test_band_resets(self):
        b = self.b + [('2018',90,x) for x in (90,100,90,100,90,100)]
        self.assertEqual(min(allocations(b)),1)

    def test_weight(self):
        for start in [0,900]:
            order = rebalance(1000,start,.25,.0025)
            self.assertAlmostEqual((start+order)/(1000-abs(order)*.0025),.25)

    def test_roundtrip(self):
        b = self.b+[('2018',100,100)]*10
        for mode in ['static','dynamic','hold']:
            v = replay(b,allocations(b),2018,mode,.001)
            self.assertAlmostEqual(-v['net'],v['cost'])
            self.assertEqual(v['changes'],0)

    def test_gap(self):
        b = self.b+[('2018',100,100),('2018',60,60)]
        t = replay(b,[1]*203+[.25],2018,'dynamic',0)
        self.assertAlmostEqual(t['dd'],40)
        self.assertEqual(t['net'],-400)

    def test_missing(self):
        with self.assertRaises(ValueError):
            checked([('a',100,100),('c',100,100)],['a','b','c'])
