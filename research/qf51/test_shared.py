import unittest
from shared import allocate, latch, build, marks, CAP
from evidence import FIRST, WEEK, forward_week, liquidation_distance, report


def leg(arm,a,b,n):
    return dict(arm=arm,asset=arm.split('-')[0],start=a,end=b,sizes={'ewma':n})


class Checks(unittest.TestCase):
    def test_one_lot(self):
        ts=[leg('ALGO-120',0,2,100),leg('ALGO-240',0,4,50)]
        a=allocate(ts)
        self.assertAlmostEqual(sum(a.values()),100)
        self.assertAlmostEqual(a['ALGO-120',0],2*a['ALGO-240',0])
        self.assertEqual(a,allocate(ts[::-1]))

    def test_part_release(self):
        ts=[leg('ALGO-120',0,2,900),leg('ALGO-240',0,4,900),
            leg('ALGO-120',2,3,200),leg('WLD',2,3,100),leg('ALGO-120',4,5,50)]
        a=allocate(ts)
        self.assertEqual(a['ALGO-120',2],0)
        self.assertAlmostEqual(a['WLD',2],CAP/2)
        self.assertEqual(a['ALGO-120',4],50)

    def test_proportional_assets(self):
        a=allocate([leg('ALGO-120',0,2,200),leg('WLD',0,3,100)])
        self.assertAlmostEqual(a['WLD',0],CAP/3)

    def test_no_future(self):
        ts=[leg('ALGO-120',0,2,50),leg('WLD',1,3,100)]
        self.assertEqual(allocate(ts)['ALGO-120',0],allocate(ts[:1])['ALGO-120',0])

    def test_latch(self):
        arms={'a':'ALGO','b':'ALGO','w':'WLD'}
        self.assertEqual(latch(False,arms,dict(a=-5,b=-5,w=6)),(True,True))
        self.assertEqual(latch(False,arms,dict(a=-4,b=-2,w=-4)),(True,True))
        self.assertEqual(latch(True,arms,{}),(True,None))
        self.assertEqual(latch(True,arms,dict(a=0,b=0,w=1)),(True,False))
        self.assertEqual(latch(True,{},{}),(False,False))

    def test_history(self):
        d,lots=build()
        self.assertEqual(len(marks()),10515)
        self.assertEqual(len(lots),39)
        self.assertEqual(len({t['lot'] for t in lots if t['shared']>0 and t['arm'].startswith('ALGO')}),8)
        self.assertEqual(d['shared']['hit_minutes'],0)
        self.assertAlmostEqual(d['joint']['net'],61.70097992681)
        self.assertAlmostEqual(d['shared']['net'],14.6678512738)
        self.assertAlmostEqual(d['shared']['shock']['5']['loss'],10)
        self.assertGreater(d['shared']['shock']['10']['loss'],10)
        for t in lots:
            live=[r for r in lots if r['start']<=t['start']<r['end'] and r['shared']>0]
            self.assertLessEqual(sum(r['shared'] for r in live),CAP+1e-8)
            self.assertLessEqual(len({r['lot'] for r in live if r['arm'].startswith('ALGO')}),1)

    def test_liquidation(self):
        self.assertIsNone(liquidation_distance(1,None,1))
        self.assertAlmostEqual(liquidation_distance(100,90,1),.1)
        self.assertAlmostEqual(liquidation_distance(100,110,-1),.1)

    def test_no_fill(self):
        d=report()
        self.assertTrue(all(v['fills']==0 for v in d['model_delay_min'].values()))
        a=d['unrelated_depth_snapshot']['ALGO-USDT-SWAP']['asks']
        self.assertEqual(a['levels'],2)
        self.assertFalse(a['fill_confirmed'])

    def test_forward(self):
        def week():
            for m in range(FIRST,FIRST+WEEK,60000):
                for arm in ('ALGO-120','ALGO-240','WLD'):
                    yield dict(ms=m,arm=arm,rule='QF51-v1',received=m+2,exchange_ms=m+1,
                               complete=True,mark=1,bid=.99,ask=1.01,bid_size=10,ask_size=10,order=False)
        self.assertTrue(forward_week(FIRST,FIRST+WEEK,week()))
        self.assertFalse(forward_week(FIRST,FIRST+WEEK-1,week()))
        self.assertFalse(forward_week(FIRST-WEEK,FIRST,week()))
        a=next(week())
        self.assertFalse(forward_week(FIRST,FIRST+WEEK,[a,a]))
        self.assertFalse(forward_week(FIRST,FIRST+WEEK,[dict(a,order=True)]))
        self.assertFalse(forward_week(FIRST,FIRST+WEEK,[]))
