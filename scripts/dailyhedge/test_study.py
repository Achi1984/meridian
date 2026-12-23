import unittest
import numpy as np
from study import account,features,validate


class Model(unittest.TestCase):
    def setUp(self):
        self.p=[(.05,True,True,False)]*5
        self.m=np.ones((6,721))
        self.f=np.zeros_like(self.m)
        self.x=np.ones(6)
        self.day=('2022-01-01','early',True,True,self.p,self.m,self.f,self.x)

    def simulate(self,k=5,rule='base'):
        return account([self.day],k,False,rule,.001)

    def test_equal_budget(self):
        for k in (1,3,5):
            stats,log=self.simulate(k)
            self.assertAlmostEqual(log[0]['nominal'],200)
            self.assertAlmostEqual(stats['net'],-.4)

    def test_veto(self):
        self.p[0]=(.05,True,True,True)
        self.p[1]=(.05,False,False,False)
        self.assertAlmostEqual(self.simulate(3,'veto')[1][0]['nominal'],200/3)
        self.assertAlmostEqual(self.simulate(3,'known')[1][0]['nominal'],400/3)
        self.assertEqual(self.simulate(1,'veto')[0]['n'],0)

    def test_payments(self):
        self.f[0,-1]=.003
        self.f[1,-1]=.01
        self.x[1]=.9
        self.assertAlmostEqual(self.simulate(1)[0]['net'],10+.7-.39)

    def test_minute_liquidation(self):
        self.m[1,31]=11
        stats,log=self.simulate(1)
        self.assertEqual(log[0]['elapsed'],31)
        self.assertEqual(stats['liquidations'],1)
        self.assertAlmostEqual(stats['net'],-1013.4)

    def test_funding_transition(self):
        path=[1]*13
        self.assertFalse(validate(([1,1],path,[(0,1,0),(1,1,0),(4,4,0),(8,4,0),(12,4,0)],[])))
        self.assertEqual(validate(([1,1],path,[(0,8,0),(12,4,0)],[])),'funding gap')
        self.assertEqual(validate(([1,1],path,[(0,8,0)],[])),'funding end')

    def test_signal_cutoff(self):
        r=dict(volume=0,illiquid=0,accel=0,dom='1')
        w=([],[],[(-32,8,-.01),(-24,8,.01),(0,8,.02)],[100,110])
        risks,known,selected=features(r,w)
        self.assertEqual((sum(risks),known,selected),(2,True,False))
        w[-1][1]=None
        self.assertFalse(features(r,w)[1])

    def test_capital_replay(self):
        rows=[self.day,('b',*self.day[1:])]
        log=account(rows,1,False,'base',.001)[1]
        self.assertAlmostEqual(log[1]['nominal'],199.92)
        log=account(rows,1,False,'base',.001,['2022-01-01'])[1]
        self.assertAlmostEqual(log[0]['nominal'],200)

    def test_fill(self):
        from repair import fill
        self.assertEqual(fill([None,3,None],[2,4,None]),[2,3,None])
        with self.assertRaises(ValueError):
            fill([1,2],[1])
