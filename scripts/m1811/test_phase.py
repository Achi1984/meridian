import unittest
from phase import classify,features,guard
from stats import stress,holm
import pandas as pd
import numpy as np
class Test(unittest.TestCase):
    def setUp(self):guard()
    def test_priority(self):self.assertEqual(classify(20,50,60,100,1)[0],'panic')
    def test_boundary(self):self.assertEqual(classify(50,49,48,100,4)[0],'recovery')
    def test_zero_accel(self):
        self.assertFalse(classify(50,49,48,100,4)[3])
        self.assertFalse(classify(30,40,50,100,4)[4])
    def test_scale(self):
        phase,v,a,l,s,p=classify(30,50,60,100,4)
        self.assertEqual((phase,l,s,p),('onset',False,True,False))
        self.assertAlmostEqual(v,-.05)
        self.assertAlmostEqual(a,-.00625)
    def test_pause(self):
        for t in [(10,20,45),(30,30,30),(40,25,30)]:
            self.assertTrue(classify(*t,100,24)[5])
    def test_invalid(self):
        with self.assertRaises(ValueError):classify(1,2,3,0,1)
    def test_coverage(self):
        rows=[['2024-01-01',str(i),i,1,1,2,3,4,50,40] for i in range(1,11)]
        rows += [['2024-01-01',s,0,1,1,1,1,1,40,50] for s in ['BTCUSDT','ETHUSDT']]
        q=pd.DataFrame(rows,columns='day c rank h p0 p1 p2 p3 v0 v1'.split())
        q.loc[0,'p2']=np.nan
        self.assertTrue(features(q).iloc[0].covered)
        q.loc[1,'p1']=np.nan
        r=features(q).iloc[0]
        self.assertEqual((r.stage,r.long,r.short,r.pause),('missing',True,True,False))
    def test_remove(self):
        q=pd.DataFrame({'pnl':[10,5,-4,-1],'week':[1,1,1,2]})
        self.assertEqual(stress(q),(4,10,-1,-5,-1))
    def test_holm(self):
        np.testing.assert_allclose(holm([.002,.04,.05]+[1.]*277)[:3],[.56,1,1])
if __name__=='__main__':unittest.main()
