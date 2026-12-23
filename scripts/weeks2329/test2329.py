import unittest
from extras import settle
from study2329 import boot,band,signals
import pandas as pd

class TestResearch(unittest.TestCase):
    def test_age(self):
        self.assertEqual([band(x) for x in [6,7,14,30,60,90]],['<7','<14','<30','<60','<90','90+'])
    def test_funding(self):
        a=[[i,8,.001,100] for i in range(0,121,8)]
        a[0][2]=.7
        self.assertAlmostEqual(settle(a,100),1.5)
        for t in (a[:-1],a[1:],a[:2]+a[3:],a+a[-1:]):
            self.assertIsNone(settle(t,100))
    def test_calendar(self):
        w=pd.Series([1.,1.,1.,1.],index=['2025-01-06','2025-01-13','2025-01-20','2025-01-27'])
        self.assertEqual(list(boot(w,w.index[0],w.index[-1])),[1,1])
        self.assertEqual(list(boot(w.iloc[:1],w.index[0],w.index[-1])),[.25,.25])
