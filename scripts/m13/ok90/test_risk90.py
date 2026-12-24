import unittest
import numpy as np
import pandas as pd
from risk90 import curve,overlaps
from decision90 import select

class RiskTest(unittest.TestCase):
    def test_partial(self):
        eq,gross=curve(np.array([10.,9.,8.]),np.array([0.,.01,.07]),10,[(1,1,9),(2,2,8)])
        np.testing.assert_allclose(gross,[30,18,0])
        np.testing.assert_allclose(eq,[-.03,3+.3-.039,5+1.5-.055])
    def test_stop(self):
        eq,gross=curve(np.array([10.,9.]),np.zeros(2),0,[(1,2,11)])
        self.assertEqual(eq[-1],-2)
    def test_adjacent(self):
        a=pd.DataFrame(dict(coin=['A','A'],venue=['X','Y'],week=[1,1],net=[1,-1],start=[0,5],end=[5,9]))
        self.assertEqual(overlaps(a).minutes.iloc[0],0)
    def test_limits(self):
        data=pd.DataFrame(dict(name=['Mix','Binance','OKX']*2,bp=[10]*3+[20]*3,
            holm129=[.01]*6,ex5weeks=[1,2,3]*2,dd=[10,11,12]*2))
        d=select(data)
        self.assertFalse(d.approved.any())
        self.assertEqual(list(d[d.priority].name),['Mix'])
