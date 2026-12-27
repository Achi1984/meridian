import unittest
from monitor import maker, basket, mr


class Controls(unittest.TestCase):
    def setUp(self):
        self.state=dict(orders=1,partials=1,fills=1,expired=0)
        order=dict(signal=0,at=1000,limit=10,lot=1,lots=2,coin='X')
        pos=dict(at=2000,entry=10,qty=1,amount=10,mark=11,funding=.1,signal=0)
        self.events=[dict(order,action='post'),
                     dict(action='fill',coin='X',at=2000,qty=1,amount=10,partial=True,fee=.002,order=order),
                     dict(action='funding',coin='X',at=3000,paid=.1,price=10,rate=.01),
                     dict(action='exit',coin='X',at=4000,position=pos,cost=.0097,net=.8903)]

    def test_partial(self):
        self.assertAlmostEqual(maker(self.events,self.state)[0][2],-.1)

    def test_duplicate(self):
        for e in self.events:
            with self.assertRaises((ValueError,KeyError)):
                maker(self.events+[e],self.state)

    def test_missing(self):
        for i in range(4):
            with self.assertRaises((ValueError,KeyError)):
                maker(self.events[:i]+self.events[i+1:],self.state)

    def test_corruption(self):
        for i,changes in [(1,dict(qty=3)),(1,dict(at=1999)),(1,dict(partial=False)),
                          (1,dict(fee=0)),(2,dict(rate=-.01)),(3,dict(net=float('nan')))]:
            altered=self.events.copy()
            altered[i]=altered[i]|changes
            with self.assertRaises(ValueError):
                maker(altered,self.state)

    def test_basket(self):
        a=dict(coin='Y',at=1,amount=100,entry=10)
        pair=[dict(a,action='entry',entry_fee=.07,qty=10),
              dict(a,action='exit',exit_time=2,price=10,cost=.14,funding=-1,net=.86)]
        self.assertEqual(basket(pair)[0][2],1)
        pair[1]['funding']=1
        with self.assertRaises(ValueError):
            basket(pair)

    def test_mr(self):
        p=dict(at=1,updated=2,entry=10,mark=10,qty=10,side=-1,funding=1,net=.84,cost=.16,gross=0)
        x=dict(closed=[],positions={'Z':p},last=2)
        self.assertEqual(mr(x)[0][2],1)
        p['net']=-1.16
        with self.assertRaises(ValueError):
            mr(x)
