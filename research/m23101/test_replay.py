import unittest
from types import SimpleNamespace
import numpy as np
from replay import equity,contest,split,Q,phases


class Replay(unittest.TestCase):
    def test_partial(self):
        n=np.arange(289,dtype=float)
        self.assertEqual(split(n)[288],192.5)
        n[96]=0
        self.assertTrue((split(n)[97:]==97).all())

    def test_fees(self):
        flat=np.ones(289)
        path=[flat*(-.14),flat*100,flat]
        keep,new,equal=contest(path,path,96,288,7,.5)
        np.testing.assert_allclose([keep,new,equal],[0,-.14,-.07])

    def test_rebase(self):
        prices=np.arange(100,389)
        n=(prices-100)-(prices+100)*.0014
        path=[n,prices,np.ones(289)]
        _,new,_=contest(path,path,96,97,14,1)
        self.assertAlmostEqual(new,100/101*(95-297*.0014))

    def test_joint(self):
        a=SimpleNamespace(entry=Q,symbol='A',path=[0,-10,5],net=5,volume=[1,1,1])
        b=SimpleNamespace(entry=Q+100,symbol='ALGO',net=3)
        curve,gap=equity([a,b],{b.entry:({2*Q:-5,2*Q+100:3},set())})
        np.testing.assert_array_equal(curve,[1000,1000,985,1008])
        a.volume[1]=0
        curve,gap=equity([a,b],{b.entry:({2*Q:-5,2*Q+100:3},set())})
        self.assertEqual(gap,1)
        np.testing.assert_array_equal(curve,[1000,1000,1008])

    def test_calendar(self):
        with self.assertRaises(ValueError):
            phases(None,SimpleNamespace(entry=[1798761600000+Q]))
