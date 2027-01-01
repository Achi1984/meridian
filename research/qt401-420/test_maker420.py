import unittest
from maker420 import fill,account,pd,H,ROOT


class Tests(unittest.TestCase):
    def test_strict(self):
        for s in (1,-1):
            self.assertIsNone(fill(s,10000,9998,10002))
            self.assertEqual(fill(s,10000,9997.9,10002.1),10000-2*s)

    def test_round(self):
        self.assertEqual(fill(1,10001,9990,10010),9998.9)
        self.assertEqual(fill(-1,10001,9990,10010),10003.1)

    def test_invalid(self):
        with self.assertRaises(ValueError):
            fill(1,100,101,102)

    def test_misses(self):
        for h in H:
            x=pd.read_csv(f'tape{h}.csv')
            missed=x[x.filled==0]
            self.assertTrue(len(missed)>0)
            self.assertTrue((missed.ret==0).all())
            self.assertTrue(missed.price.isna().all())
            self.assertTrue((missed['mode']=='maker').all())

    def test_same_start(self):
        x=pd.read_csv('paired.csv')
        for _,g in x.groupby('year'):
            self.assertEqual(g.fills.nunique(),1)
            self.assertEqual(g.n.nunique(),1)

    def test_no_future(self):
        a=pd.read_csv(ROOT/'btc141-150/h240.csv',parse_dates=['time']).to_dict('records')
        for x in a:
            x['limit']=fill(x['side'],x['opening'],x['low'],x['high'])
        _,before=account(a,240,'maker',11)
        a[-1]['exit']*=1.02
        _,after=account(a,240,'maker',11)
        self.assertEqual(before[:-1],after[:-1])
        self.assertEqual(before[-1]['w'],after[-1]['w'])

    def test_reconcile(self):
        a=pd.read_csv('accounts.csv')
        for r in pd.read_csv('breakdown.csv').query('year==2026').itertuples():
            for mode in ('taker','maker'):
                x=a[(a['mode']==mode)&(a.h==r.h)&(a.bp==11)]
                self.assertAlmostEqual(x.fixed.item(),getattr(r,mode))
