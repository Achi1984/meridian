import unittest
import numpy as np
from report130 import metrics,load
from study130 import leg

class Audit(unittest.TestCase):
    def test_equal_notional(self):
        for lev in (3,5,10):
            v=metrics([lev*.10],lev)
            self.assertAlmostEqual(v['pct'],.3)

    def test_stress(self):
        for s in (-1,1):
            ret,hit=leg(s,10,.0011,100,100,np.array([100-11*s,100]),np.zeros(2))
            self.assertEqual((ret,hit),(-1,1))

    def test_carry(self):
        for s in (-1,1):
            v,_=leg(s,3,.0011,100,100,np.array([100,100]),np.array([0.,1.]))
            self.assertAlmostEqual(v,3*(-s*.01-.0022))

    def test_calendar(self):
        x=load()
        for _,g in x.groupby(['lev','bp']):
            self.assertEqual(len(g[g.tag=='hold']),121)
            self.assertEqual(len(g[g.tag=='counter']),20)
            self.assertTrue((g[g.tag!='hold'].inside==1).all())
