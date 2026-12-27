import unittest
from study import choose
from ledger131 import book

WEAK = (0,-.01,0,0,1)
FLAT = (0,0,0,0,1)


class Decisions(unittest.TestCase):
    def test_next_open(self):
        self.assertEqual(choose([(.01,WEAK),(.005,WEAK),(-.1,None),(.2,None)]),2)

    def test_volume(self):
        self.assertEqual(choose([(.01,None),(.005,(0,0,0,0,.99)),(0,None),(0,None)]),2)

    def test_block(self):
        for f in (None,FLAT,(0,-1,0,.01,0),(0,-1,0,0,float('nan'))):
            self.assertEqual(choose([(.01,None),(0,f),(0,None),(0,None)]),3)

    def test_partial(self):
        t = 1645402500000
        row = (t,t+1800000,.04,.03,'ADA')
        args = ('early',14,[],[row],{})
        trades = book(args,False,{},{},{(t,'ADA'):(t+900000,-.01)},.5)
        self.assertEqual([x['exit'] for x in trades],[t+900000,t+1800000])
        self.assertAlmostEqual(sum(x['pnl'] for x in trades),250*.01/1.0014)

    def test_calendar(self):
        t = 1798761600000
        with self.assertRaises(ValueError):
            book(('OKX',14,[],[(t,t+900000,0,0,'ADA')],{}),False,{},{},{},0)
