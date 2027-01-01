import unittest
from study import pd,account,route,weight

class Checks(unittest.TestCase):
    def test_route(self):
        self.assertEqual(route(5,0,20,-7),-7)
        self.assertEqual(route(4,500,-20,7),-10)
        self.assertEqual(route(4,0,20,7),0)

    def test_empty(self):
        self.assertEqual(account(pd.DataFrame(),2)['fixed'],0.)

    def test_joint(self):
        t=pd.Timestamp('2022-01-01')
        a=pd.DataFrame(dict(start=[t,t],symbol=['ALGO','DOT'],limit=[1.,1.],maker=[20.,-10.]))
        out=account(a,2)
        self.assertEqual((out['overlap'],out['groups'],out['fixed'],out['kelly']),(1,1,1.25,0.))

    def test_history(self):
        a=pd.DataFrame(dict(start=pd.date_range('2022-01-01',periods=32,freq='120min'),
                            symbol='DOT',limit=1.,maker=1.))
        self.assertEqual(account(a,1)['active'],1)
        self.assertEqual(weight([-.1]*100),0.)
