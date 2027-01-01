import unittest
import numpy as np
import pandas as pd
from windows140 import cases, compare, discount, factors, hold, paper, weekly, windows


class Checks(unittest.TestCase):
    def test_roundtrip(self):
        p = pd.Series([50.,100.,75.])
        full, fee = hold(p,1,.01)
        self.assertAlmostEqual(full.iloc[-1],1500*.99/1.01)
        self.assertAlmostEqual(fee,25/1.01)
        np.testing.assert_allclose(hold(p,.5,.01)[0],500+full*.5)
        np.testing.assert_allclose(hold(p,0,.01)[0],1000)

    def test_input(self):
        for p in ([1.],[1.,0.],[1.,np.nan]):
            with self.assertRaises(ValueError):
                hold(pd.Series(p),1,.001)

    def test_coverage(self):
        n = {}
        for k,p,t,f in cases():
            case = (k['era'],k['cost'],k['lag'])
            n[case] = n.get(case,0)+1
            self.assertEqual(len(t),12)
            self.assertEqual(p.index[0],t.index[0])
            self.assertEqual(p.index[0].to_period('M')+11,p.index[-1].to_period('M'))
        self.assertEqual(len(n),8)
        self.assertTrue(all(size==(45 if k[0]=='early' else 68) for k,size in n.items()))

    def test_gap(self):
        _,p,_,_ = next(cases())
        with self.assertRaises(ValueError):
            list(windows(p.loc[p.index.month!=8]))

    def test_discount(self):
        np.testing.assert_allclose(discount([.25,.25,0],[30,60,90]),[.125,1/6,0])
        for bad in [29,30.5,np.inf]:
            with self.assertRaises(ValueError):
                discount([.25],[bad])

    def test_lag(self):
        r = np.full(40,.01)
        s = r.copy()
        s[30:] = -.9
        np.testing.assert_allclose(factors(r)[:32],factors(s)[:32],equal_nan=True)
        self.assertNotEqual(factors(r)[32],factors(s)[32])

    def test_matched(self):
        a = paper()
        self.assertEqual(len(a),8)
        np.testing.assert_allclose(a.discounted_net-a.matched_net,a.timing_net,atol=1e-10)
        w = weekly()
        self.assertTrue((w.n==22).all())
        np.testing.assert_allclose(w[w.method=='discounted'].avg_factor,w[w.method=='matched'].avg_factor)


if __name__=='__main__':
    unittest.main()
