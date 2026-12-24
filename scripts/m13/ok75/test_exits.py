import unittest
from exits import slices
class Cases(unittest.TestCase):
    def test_incomplete(self):
        p=[10.]*7201
        v=[None]*7200
        v[7194]=1000.
        v[7195]=0
        self.assertEqual(slices(5,p,v,7200,None,'liquid'),[(7195,1.),(7200,4.)])

    def test_stop_first(self):
        self.assertEqual(slices(10,[1]*7201,[1e5]*7200,7195,None,'liquid'),[(7195,10)])
        self.assertEqual(slices(10,[1]*7201,[1e5]*7200,7197,None,'equal'),[(7196,2.),(7197,8.)])

    def test_prior_only(self):
        v=[0]*7200
        v[7195]=100
        self.assertEqual(slices(10,[1]*7201,v,7200,7196,'liquid'),[(7196,6.),(7200,4.)])

    def test_conservation(self):
        for m in ['instant','equal','liquid']:
            b=slices(13,[2]*7201,[300]*7200,7200,7198,m)
            self.assertAlmostEqual(sum(q for i,q in b),13)
            self.assertTrue(all(q>0 and i<=7200 for i,q in b))
