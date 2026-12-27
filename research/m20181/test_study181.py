import math,unittest
from study181 import Q,D,observe,rv,movement,passes,hurdle


class Protocol(unittest.TestCase):
    def test_past_only(self):
        p={-Q-i*D:100 for i in range(21)}
        for time in (0,Q,D):
            p[time]=1e8
        self.assertEqual(observe(p,0,7)[1:],(0,False))
        p[-Q]=110
        self.assertTrue(observe(p,0,14)[2])
        del p[-Q-D]
        self.assertEqual(observe(p,0,14)[1:],(None,False))

    def test_threshold(self):
        p={-Q-i*D:1000 for i in range(21)}
        p[-Q]=1028
        self.assertFalse(observe(p,0,7)[2])
        p[-Q]=1029
        self.assertTrue(observe(p,0,7)[2])
        self.assertFalse(observe(p,0,14)[2])
        self.assertIsNone(hurdle([100]*20+[float('nan')],7))

    def test_grid(self):
        p={i*Q:1. for i in range(-97,97)}
        p[D]=2.
        m=movement(p,0)
        self.assertEqual(m['pre'],0)
        self.assertAlmostEqual(m['post'],100*math.log(2))
        self.assertEqual((m['high'],m['low'],m['gross']),(100,0,100))
        del p[-Q]
        self.assertIsNone(rv(p,-Q))

    def test_approval(self):
        self.assertTrue(passes(3,2,1,1,14.99))
        for args in [(3,2,1,1,15),(3,2,0,1,1),(3,2,1,-1,1),(3,3,1,1,1)]:
            self.assertFalse(passes(*args))
