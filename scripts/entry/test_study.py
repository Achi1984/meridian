import unittest
from study import votes, select, stats, describe, passes


class EntryTest(unittest.TestCase):
    def setUp(self):
        self.r = dict(t=500000,day='2025-01-03',session='2025-01-02',side=1,
                      closes=list(range(100,145)),volumes=[1]*15+[2]*15,
                      ft=480000,rate=-.001,oi=[10,20],dominance=[50,51],
                      dt=259200,coin='BTCUSDT',spy=[1,2],qqq=[1,2])

    def test_direction(self):
        self.assertTrue(votes(self.r)['phase'])
        self.assertTrue(votes(self.r)['dominance'])
        self.r['coin']='ETHUSDT'
        self.assertFalse(votes(self.r)['dominance'])
        self.r['side']=-1
        v=votes(self.r)
        self.assertTrue(v['dominance'])
        self.assertFalse(v['phase'] or v['us'] or v['funding'])

    def test_future(self):
        for k,x in [('session',self.r['day']),('dt',327141),('ft',499040)]:
            with self.assertRaises(AssertionError):
                votes(dict(self.r,**{k:x}))

    def test_fixed_threshold(self):
        self.assertFalse(select(dict(a=True,b=True,c=True,d=None)))
        self.assertTrue(select(dict(a=True,b=True,c=True,d=True)))
        self.assertIsNone(votes(dict(self.r,oi=[None,1]))['oi'])

    def test_volume_and_volatility(self):
        a = dict(self.r,closes=[5]*44+[7],volumes=[1]*30)
        self.assertTrue(votes(a)['volatility'])
        self.assertFalse(votes(a)['volume'])
        self.assertFalse(votes(dict(a,closes=[5]*45))['volatility'])

    def test_us_and_funding(self):
        v=votes(dict(self.r,qqq=[2,1],rate=0))
        self.assertFalse(v['us'])
        self.assertTrue(v['funding'])

    def test_stats(self):
        rows=[dict(side=1,net=x,stress=x-1,day=str(i),a=x>0)
              for i,x in enumerate([-3,1,7,-4,1,0])]
        st=stats(rows[::-1])
        self.assertEqual((st['dd'],st['ex5'],st['double_ex5']),(4,-4,-5))
        self.assertEqual(describe(rows,'a')['pct_winners'],100)
        self.assertIsNone(stats(rows[:5])['ex5'])

    def test_hurdle(self):
        s=dict(long=10,short=10,double_ex5=.01,total=10,dd=5)
        self.assertTrue(passes(s,dict(total=9,dd=5)))
        self.assertFalse(passes(s,s))
        self.assertFalse(passes(dict(s,short=9),dict(total=9,dd=5)))
