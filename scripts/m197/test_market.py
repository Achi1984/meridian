import unittest
from market import STEP, MIN, END, SYMBOLS, endpoints, factors, market

T=1704067200000

class TestMarket(unittest.TestCase):
    def test_grid(self):
        self.assertEqual(endpoints(T),(T-15*MIN,T+225*MIN))
        for t in (T+MIN,END-STEP,1798758000000):
            with self.assertRaises(ValueError):
                endpoints(t)

    def test_signals(self):
        with self.assertRaises(ValueError):
            market([T]*123)

    def test_causal(self):
        a,b=endpoints(T)
        panel={s:{a:100,b:100+v,b+STEP:9999} for s,v in
               zip(SYMBOLS,(2,1,-1,1,2,-1,-2,0))}
        flow={(T+210*MIN,30):dict(perp=.5,spot=.7),
              (T+211*MIN,30):dict(perp=1,spot=1)}
        d=factors(panel,T,flow)
        self.assertEqual(d['median'],0)
        self.assertEqual(d['breadth'],2)
        self.assertAlmostEqual(d['algo'],.02)
        self.assertAlmostEqual(d['btc'],.01)
        self.assertAlmostEqual(d['eth'],-.01)
        self.assertEqual((d['perp'],d['spot']),(.5,.7))

    def test_missing(self):
        with self.assertRaises(KeyError):
            factors({s:{T-STEP:100} for s in SYMBOLS},T,{})
