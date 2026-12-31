import unittest
from budget import Trade, read, run, path, allocate, exposure, multiplier, quality, evaluate


class Budget(unittest.TestCase):
    def test_receipt(self):
        old = Trade('WLD',0,1,7,5,0)
        self.assertEqual(multiplier([old],'WLD',7),1)
        self.assertAlmostEqual(multiplier([old],'WLD',8),.01/(.94*.0001+.06*.0025)**.5)
        self.assertEqual(multiplier([old],'ALGO-120',8),1)

    def test_proportional(self):
        w = Trade('WLD',0,4,5,2,.1)
        a,b = [Trade(k,1,5,6,3,.1) for k in ('ALGO-120','ALGO-240')]
        pos = allocate([b,w,a],False,True)
        self.assertEqual(pos,{w:1,a:.45,b:.45})
        self.assertEqual(pos,allocate([a,b,w],False,True))

    def test_closed_before_open(self):
        a,b = [Trade('ALGO-120',i,i+1,i+5,1,0) for i in [0,1]]
        self.assertEqual(allocate([a,b],False,True),{a:1,b:1})

    def test_fixed_factors(self):
        ts,_ = read()
        by_time = allocate(ts,True,True)
        for t in ts:
            prefix = [u for u in ts if u.start<=t.start]
            self.assertEqual(allocate(prefix,True,True)[t],by_time[t])
        self.assertAlmostEqual(exposure(by_time)['peak'],1000)
        self.assertEqual(sum(f==0 for f in by_time.values()),1)

    def test_path(self):
        p = path([(0,2),(1,-3),(1,1),(3600001,2),(7200001,-5)])
        self.assertEqual(p['recovery_hours'],[1])
        self.assertTrue(p['unrecovered'])
        self.assertEqual(p['max_closed_dd'],5)
        self.assertEqual(p['loss_run'],1)

    def test_no_phantom(self):
        a = Trade('ALGO-120',1,5,6,-3,.5)
        b = Trade('WLD',2,3,4,1,.1)
        c = Trade('ALGO-120',0,1,2,-2,.2)
        r = evaluate({a:1,b:0,c:1})['total']
        self.assertEqual(r['closed']['loss_run'],2)
        self.assertAlmostEqual(r['stress']['net'],-5.7)

    def test_quality(self):
        ts = [Trade('WLD',i,i+1,i+1,v,0) for i,v in enumerate([1]*5+[-1]*5)]
        self.assertIsNone(quality(ts[:-1])['latest'])
        self.assertTrue(quality(ts)['latest']['warning'])

    def test_ts68(self):
        d,_ = run()
        r = d['scenarios']['original']
        self.assertEqual(r['exposure']['both_hours'],17.25)
        self.assertEqual(r['exposure']['triple_hours'],7.5)
        self.assertEqual(r['exposure']['peak'],2100)
        self.assertEqual(r['exposure']['over_hours'],24.75)
        self.assertIsNone(d['open_excluded']['net'])
        self.assertAlmostEqual(r['total']['closed']['net'],116.61545671468)
        self.assertEqual(d['scenarios']['limit']['exposure']['over_hours'],0)
