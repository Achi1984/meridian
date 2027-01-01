import unittest
import pandas as pd
from stress import net, breach, summarize


class Checks(unittest.TestCase):
    def test_fee(self):
        for s in (-1,1):
            self.assertAlmostEqual(net(100,100,0,s,7,10),-.014)

    def test_funding(self):
        self.assertAlmostEqual(net(100,100,1,-1,0,3),.03)
        self.assertAlmostEqual(net(100,100,1,1,0,3),-.03)

    def test_sides(self):
        self.assertAlmostEqual(net(10,12,.1,1,7,5)+net(10,12,.1,-1,7,5),-.0154)

    def test_buffer(self):
        self.assertTrue(breach(100,90,0,1,7,10))
        self.assertFalse(breach(100,90,0,1,7,5))
        self.assertTrue(breach(100,110,0,-1,7,10))

    def test_strict_history(self):
        g=pd.DataFrame(dict(time=pd.date_range('2026',periods=32,freq='120min'),
                            lev=10,r=.1,hit=False))
        self.assertEqual(summarize(g.iloc[:31])['kelly_used'],0)
        self.assertEqual(summarize(g)['kelly_used'],1)
        self.assertAlmostEqual(summarize(g)['kelly_pct'],.25)
