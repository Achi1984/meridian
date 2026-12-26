import unittest
from relative import *

class Tests(unittest.TestCase):
    def setUp(self):
        self.t=CUT
        self.panel={s:{CUT-97*STEP:100.,CUT-STEP:100.,CUT:1000.} for s in ('ALGO',*CONTROLS)}
    def test_exact_24h(self):
        self.assertEqual(anchors(CUT),(CUT-97*STEP,CUT-STEP))
        self.assertEqual(anchors(CUT)[1]-anchors(CUT)[0],86400000)
    def test_equal_belongs_to_le(self):
        self.assertFalse(any(compare(self.panel,CUT)[1].values()))
    def test_no_future(self):
        self.panel['ALGO'][CUT-STEP]=102.
        self.panel['ALGO'][CUT]=1.
        self.assertTrue(all(compare(self.panel,CUT)[1].values()))
    def test_median(self):
        for s,x in zip(PEERS,(0.1,97,103,112,5000)):
            self.panel[s][CUT-STEP]=x
        self.assertAlmostEqual(compare(self.panel,CUT)[0]['peers'],3.)
    def test_missing(self):
        self.panel['BTC'].pop(CUT-STEP)
        self.assertRaises(KeyError,compare,self.panel,CUT)
    def test_lock(self):
        self.assertRaises(ValueError,anchors,1798758000000)
