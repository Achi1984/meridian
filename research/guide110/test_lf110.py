import unittest
from lf110 import H, checked, overlap, bootstrap


def fixture(side=1):
    t = dict(start=0, end=11*H, entry=100, exit=100, side=side,
             stop=100-side*5, reason='time', funding=0)
    path = [dict(ts=H*i, open=100, high=101, low=99, close=100,
                 target=100+10*side, rate=0) for i in range(48)]
    return t, path


class FlushDuration(unittest.TestCase):
    def test_conflict_and_gap(self):
        for side in (-1, 1):
            t, p = fixture(side)
            p[12].update(open=100-7*side, high=111, low=89)
            r = checked(t,p)
            self.assertEqual(r[12]['hours'],12)
            self.assertEqual(r[24]['exit'],100-7*side)
            self.assertEqual(r[24],r[48])
            self.assertAlmostEqual(r[24][8],(-7-.0008*(200-7*side))/5.16)

    def test_funding_and_cost(self):
        t, p = fixture(-1)
        p[0]['rate'] = .01
        p[22]['close'] = 99
        p[23].update(low=89,rate=.001)
        p[24]['rate'] = .2
        r = checked(t,p)[24]
        self.assertAlmostEqual(r['funding'], .099)
        self.assertEqual(r['exit'],90)
        self.assertAlmostEqual(r[16], (10+.099-.0016*190)/5.16)

    def test_time_and_integrity(self):
        t, p = fixture()
        p[-1]['close'] = 101
        r = checked(t,p)
        self.assertEqual(r[24]['hours'],24)
        self.assertEqual(r[48]['exit'],101)
        with self.assertRaises(ValueError):
            checked(t,p[:-1])
        with self.assertRaises(ValueError):
            checked(t,[p[1]]+p[1:])
        p[11]['close'] = 99
        with self.assertRaises(ValueError):
            checked(t,p)

    def test_occupancy_and_bootstrap(self):
        rows = [{'symbol':s,'start':a,24:{'end':z}} for s,a,z in
                [('BTC',0,10),('BTC',10,16),('ETH',1,5),('BTC',17,20)]]
        self.assertEqual(overlap(rows,24),1)
        self.assertEqual(bootstrap({1:[1,1],2:[1]}),(1,1))
