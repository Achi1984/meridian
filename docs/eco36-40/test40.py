import unittest
from check40 import net,D
class Cash(unittest.TestCase):
    def pair(self,d=1):
        return [dict(leg=k,direction=s,value=D(v),fee=D(v)*7/10000,impact=D('.1')) for k,s,v in
            [('entry',d,100),('exit',-d,105)]]
    def test_credit(self):
        self.assertEqual(net(self.pair(),D('-1')),(D('5.8565'),D('5.513')))
    def test_short(self):
        self.assertEqual(net(self.pair(-1),D(1)),(D('-6.1435'),D('-7.487')))
    def test_missing(self):
        with self.assertRaises(ValueError):net(self.pair()[:1],D(0))
    def test_fee(self):
        x=self.pair()
        x[0]['fee']=D('0')
        with self.assertRaises(ValueError):net(x,D(0))
