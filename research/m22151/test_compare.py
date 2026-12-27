import unittest
import pandas as pd
import numpy as np
from compare191 import stress,band,reject
from rotation151 import features,result,NAMES,Q


class Compare(unittest.TestCase):
    def test_overlap(self):
        g=pd.DataFrame(dict(failed=[1,1,0,0],tired=[1,np.nan,0,np.nan]))
        r,u=reject(g,'both')
        self.assertEqual(list(r),[True,True,False,False])
        self.assertEqual(list(u),[False,False,False,True])

    def test_removed(self):
        self.assertEqual(stress([-3,1,0,2]),-3)
        self.assertEqual(stress([1,2,3,4,5,6]),1)

    def test_band(self):
        np.testing.assert_allclose(band([0.5]*11),[.5,.5])

    def test_asof(self):
        t=97*Q
        bars={s:{i*Q:(10,11,8,10,1) for i in range(97)} for s in NAMES}
        b=bars[NAMES[0]]
        b[0]=(10,11,8,9,1)
        b[96*Q]=(10,12,8,10,2)
        f=features(bars,t,NAMES[0])
        self.assertEqual((f['failed'],f['tired'],f['volume_ratio']),(1,1,2))
        b[t]=(50,90,10,40,500)
        self.assertEqual(f,features(bars,t,NAMES[0]))
        b[96*Q]=(10,11,8,10,1)
        self.assertEqual(features(bars,t,NAMES[0])['failed'],0)

    def test_funding_and_cost(self):
        bars={i*Q:(100,100,100,100,1) for i in range(3)}
        rates={Q:.5,2*Q:.01}
        self.assertAlmostEqual(result(bars,rates,Q,2*Q,7,1)[0],-1.14)
        self.assertAlmostEqual(result(bars,rates,Q,2*Q,7,-1)[0],.86)

    def test_lock(self):
        with self.assertRaises(ValueError):
            result({}, {},1796083200000-Q,1796083200000,7,1)
