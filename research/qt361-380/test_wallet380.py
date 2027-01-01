import unittest
from wallet380 import account,combine,grid
import pandas as pd

class Audit(unittest.TestCase):
    def test_loss(self):
        self.assertEqual(combine([-.5]*3,[1]*3),(.5,0))
        self.assertEqual(combine([-1]*3,[1]*3),(0,-1))

    def test_no_reload(self):
        self.assertEqual(combine([1]*3,[-1]*3),(1,0))

    def test_bad_legs(self):
        for x in ([0],[-2,0,0],[0,float('nan'),0]):
            with self.assertRaises(ValueError):
                combine(x,[0]*3)

    def test_budget(self):
        events=[(str(d.date()),{'hold':[.1]*3}) for d in pd.date_range('2025-01-01',periods=35,freq='8D')]
        events.append(('2026-01-01',{'cut':[-.5]*3,'counter':[1]*3}))
        for lev in (3,5,10):
            t,r=account(events,'reverse',lev,11)
            self.assertAlmostEqual(r[0]['margin']*lev,30)
            self.assertEqual(t['kelly'],1000)
            self.assertEqual(r[0]['prior'],35)

    def test_parity(self):
        a=pd.read_csv('../btc121-130/baskets.csv')
        b=pd.read_csv('../btc121-130/results.csv')
        for (lev,bp),z in a.groupby(['lev','bp']):
            events=list(grid(z))
            for arm,tag in [('hold','hold'),('exit','cut'),('counter','counter')]:
                c,_=account(events,arm,lev,bp)
                v=b[(b.year==2026)&(b.lev==lev)&(b.bp==bp)&(b.arm==tag)&(b.side==0)]
                self.assertAlmostEqual(c['fixed'],1000+10*v.pct.item(),7)

    def test_lookahead(self):
        a=pd.read_csv('../btc121-130/baskets.csv')
        ev=list(grid(a.query('lev==3 and bp==11')))
        _,before=account(ev,'reverse',3,11)
        for k in ev[-1][1]:
            ev[-1][1][k]=[1]*3
        _,after=account(ev,'reverse',3,11)
        self.assertEqual(before[:-1],after[:-1])
        self.assertEqual(before[-1]['margin'],after[-1]['margin'])
