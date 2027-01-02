import unittest
from rules import *


class Rules(unittest.TestCase):
    def test_efficiency(self):
        self.assertEqual(efficiency([2]*15),0)
        self.assertEqual(efficiency(list(range(15,0,-1))),-1)
        self.assertEqual(efficiency(list(range(1,16))),1)
        self.assertAlmostEqual(efficiency([1]*13+[4,3]),.5)

    def test_invalid(self):
        for a in ([1]*14,[1]*14+[math.nan],[1]*14+[0]):
            with self.assertRaises(ValueError):
                efficiency(a)

    def test_divergence(self):
        bars = [(1,i+1,10) for i in range(22)]
        self.assertFalse(features(bars,22)['divergence'])
        bars[-1] = (1,22,9)
        self.assertTrue(features(bars,22)['divergence'])
        bars[-1] = (1,15,9)
        self.assertFalse(features(bars,22)['divergence'])

    def test_lookahead(self):
        bars = [(1,i+1,1) for i in range(22)]
        self.assertEqual(features(bars,22),features(bars+[(1,1000,1)],22))

    def test_joint(self):
        a = [(10,9,1)]*23
        d = {'BTC':a,'ETH':a}
        self.assertTrue(extra('joint',d,21,22,'ETH'))
        self.assertFalse(extra('joint',d,21,22,None))
        d['ETH'] = [(10,10,1)]*23
        self.assertFalse(extra('joint',d,21,22,'ETH'))

    def payload(self):
        day = date(2027,1,4)
        return dict(day=str(day),dates=[str(day-timedelta(days=i)) for i in range(228,0,-1)],
                    bars={k:[(i,i,1) for i in range(1,229)] for k in COINS},
                    hot=True,asof='2027-01-02')

    def test_reset(self):
        r = forward(self.payload())
        self.assertEqual(r['monday_targets'],{'BTC':.5})
        self.assertTrue(all(x is None for x in r['first_cut'].values()))

    def test_bad_vintage(self):
        for field,value in [('asof','2027-01-03'),('hot',None),('day','2027-01-05')]:
            p = self.payload()
            p[field] = value
            with self.assertRaises(ValueError):
                forward(p)
