import unittest
import pandas as pd
from sim80 import floor_step,bundle
from depth80 import walk,quotes

class Audit(unittest.TestCase):
    def test_rounding(self):
        self.assertAlmostEqual(floor_step(.3,.1),.3)
        self.assertEqual(floor_step(4.99,1),4)
        self.assertEqual(floor_step(4.99,0),4.99)

    def test_small(self):
        self.assertEqual(bundle([(1,2),(2,3),(3,6)],3,[1]*4,1),[(2,5),(3,6)])
        self.assertEqual(bundle([(1,9),(2,1)],2,[1]*3,1),[(2,10)])

    def test_deadline(self):
        self.assertEqual(bundle([(1,2),(2,1)],2,[1]*3,1),[(2,3)])
        self.assertEqual(bundle([(1,5.2),(2,4.8)],2,[1]*3,1),[(1,5),(2,5)])

    def test_book(self):
        asks=[[1,3],[2,4],[4,2]]
        self.assertEqual(walk(asks,7),(11/7,2))
        self.assertIsNone(walk(asks,10))
        with self.assertRaises(ValueError): walk(asks[::-1],1)

    def test_previous(self):
        q=quotes()
        self.assertEqual(len(q),716)
        self.assertEqual(sum(k[3]==0 for k in q),179)
        f=pd.read_csv('results.csv')
        self.assertFalse(f.approved.any())
        self.assertEqual(f[f['mode']=='bundle'].offgrid.sum(),0)
        self.assertEqual(len(pd.read_csv('family.csv')),122)
