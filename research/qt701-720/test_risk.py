import unittest
from path720 import drawdown,evaluate,np,load,envelope

class Risk(unittest.TestCase):
    def test_dd(self):
        self.assertAlmostEqual(drawdown([100,110,88,103]),20)
    def test_path(self):
        x=evaluate(np.array([[50.,-50.,10.]]),np.ones(1))
        self.assertAlmostEqual(x['closed'],0)
        self.assertAlmostEqual(x['intraday'],100*100/1050)
    def test_invalid(self):
        for x in [0,-1,np.nan,np.inf]:
            with self.assertRaises(ValueError):
                drawdown([100,x])
    def test_reconcile(self):
        d,f=load()
        for s in ['ALGO','XRP']:
            r=next(d[(d.symbol==s)&(d.paid!=0)].itertuples())
            a,x=envelope(r,f,1)
            b,y=envelope(r,f,2)
            self.assertEqual(len(a),243)
            self.assertAlmostEqual(a[-1]-b[-1],r.fee)
            self.assertAlmostEqual(y-x,(7 if r.fast else 2)/10000)
            self.assertTrue((a>=b).all())
