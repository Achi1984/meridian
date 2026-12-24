from datetime import date
from types import SimpleNamespace
import unittest
import numpy as np
from run50 import checked_cap,decide,simulate,stress


class Controls(unittest.TestCase):
    def test_limit(self):
        for d in (None,np.nan,0,-1,np.inf,499.99):
            self.assertEqual(checked_cap(50,d),0)
        self.assertEqual(checked_cap(50,500),5)
        self.assertEqual(checked_cap(50,6000),50)

    def test_next(self):
        x=np.array([0,-.005,0,0])
        self.assertEqual(decide(x,None,3),(2,'funding'))
        self.assertEqual(decide(x,2,3),(2,'funding'))
        self.assertEqual(decide(x,1,3),(1,'squeeze'))
        self.assertEqual(decide(x,2,2),(None,None))

    def test_delay(self):
        stop=(1,1.1,'stop')
        px=[1,1.02,1.3]
        self.assertEqual(stress(stop,px,'delay'),(2,1.3,'stop'))
        self.assertEqual(stress(stop,px,'extreme'),(2,1.56,'stop'))
        self.assertEqual(stress((2,1,'time'),px,'gap'),(2,1,'time'))

    def test_skip(self):
        def signal(c,d):
            return SimpleNamespace(coin=c,depth=d,day=date(2026,1,1),price=np.ones(3),
                side=-1,stop=(2,1,'time'),vol=.1,funding=np.zeros(3),alarm=None,part=None,cause=None)
        stats,fills=simulate([signal('A',None),signal('B',600),signal('C',800)],10,checked_cap)
        self.assertEqual((stats['depth'],stats['same_day']),(1,1))
        self.assertEqual((fills[0]['coin'],fills[0]['amount']),('B',6))
