import unittest
from study import rate_grid,signal,portfolio,summary

class Tests(unittest.TestCase):
    def test_rule(self):
        bars=[[100,101,100,2] for _ in range(96)]+[[102,103,101,3]]
        self.assertTrue(signal(bars))
        bars[-1][-1]=2.99
        self.assertFalse(signal(bars))

    def test_funding(self):
        events=[[i*3600,8,.01] for i in (0,8,16)]
        self.assertEqual(rate_grid(8*3600,events),(.01,{}))
        self.assertEqual(rate_grid(4*3600,events),(.01,{16:.01}))
        with self.assertRaises(ValueError): rate_grid(4*3600,events[::2])

    def test_synchronous(self):
        rows=[dict(t=0,path=[0,x],net=x,double=x,month='2022-01',gross=x,cost=0,paid=0)
              for x in (-1,1)]
        self.assertEqual(portfolio(rows)['dd'],0)
        self.assertIsNone(summary(rows)['stress'])

    def test_trim(self):
        rows=[dict(net=x,double=x-1) for x in range(7)]
        self.assertEqual(summary(rows)['stress'],-1)
