import unittest
from run15 import book,decode,SimpleNamespace,pd,np

class Checks(unittest.TestCase):
    def setUp(self):
        self.r=SimpleNamespace(day='2024-01-01',coin='X')
        self.x=dict(errors=[],bars=[[10,11,9,10]]*120,exit=10.,volume=100,
                    rates=[[i,0,.001,10] for i in range(0,7201,480)])

    def test_expiry(self):
        v,status=decode(self.r,self.x)
        self.assertEqual(status,'ok')
        self.assertAlmostEqual(v[2][-1],.015)

    def test_delay(self):
        self.x['rates'][1][1]=500
        self.x['rates'][-1][1]=500
        v,_=decode(self.r,self.x)
        self.assertEqual(v[2][8],0)
        self.assertEqual(v[2][9],.001)
        self.assertAlmostEqual(v[2][-1],.014)

    def test_gap(self):
        self.x['rates'].pop(1)
        self.assertEqual(decode(self.r,self.x)[1],'funding')

    def test_scope(self):
        self.r.day='2026-11-26'
        with self.assertRaises(ValueError):
            decode(self.r,self.x)

    def test_bid(self):
        x=dict(factor=2,book=[5,[[100,1],[99,1]],[101,1]])
        self.assertAlmostEqual(book(x)['vwap'],99.8)
        x['book'][0]=60001
        self.assertFalse(book(x))

    def test_results(self):
        t=pd.read_csv('results.csv')
        for r in t[(~t.omit)&(t.bps==7)].itertuples():
            z=pd.read_csv(r.group+r.venue+'.csv')
            self.assertEqual(len(z),r.n)
            self.assertAlmostEqual(z.net.sum(),r.net,places=5)
            w=z.groupby(pd.to_datetime(z.day).dt.strftime('%G-%V')).net.sum()
            self.assertAlmostEqual(w.sum()-w.clip(lower=0).nlargest(5).sum(),r.ex5weeks,places=5)
