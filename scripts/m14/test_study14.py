import unittest
import numpy as np
from study14 import signal,settle
from archive14 import replay

class TestResearch(unittest.TestCase):
    def test_wait(self):
        a=np.full(7201,100.)
        a[1440]=105
        self.assertEqual(signal(a,None,'long'),1441)
        self.assertEqual(signal(a,1440,'short'),1441)
        self.assertIsNone(signal(a,1441,'short'))
        self.assertIsNone(signal(a,None,'short'))

    def test_risk(self):
        a=np.full(7201,100.)
        a[3:5]=[90,87]
        f=np.zeros(7201)
        f[2:]=.04
        f[4:]=.05
        r=settle(a,f,2,'long',.01)
        self.assertEqual(r['end'],4)
        self.assertAlmostEqual(r['funding'],-.25)
        self.assertAlmostEqual(r['gross'],-3.25)
        self.assertIsNone(settle(a,f,2,'short',1))

    def test_book(self):
        stream=[('snapshot',dict(ts=1,bids=[[12,1],[11,1]],asks=[[13,2]])),
                ('update',dict(ts=2,bids=[[12,0]],asks=[]))]
        a=replay(stream,[2,3])
        self.assertEqual(a[2]['bid'],12)
        self.assertEqual(a[3]['bid'],11)
