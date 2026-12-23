import unittest
import numpy as np
from study import score,window,sizes,account


class Model(unittest.TestCase):
    def setUp(self):
        self.c=dict(oi_before='100',oi_after='101',dominance_delta='-1',stable_delta='1000')
        self.flows=[[10,6],[20,12]]
        self.e=[[10,5],[10,5]]
        self.events=[(-32,8,-.01),(-24,8,.01),(-16,8,.01),(-8,8,.01),(0,8,.01),(8,8,.001)]
        self.active=[(.05,1,1),(.05,0,-1),(.05,0,1)]

    def test_vote(self):
        self.assertEqual(score(self.c,1,self.flows,self.e,self.events),[1]*6)
        self.flows[0]=None
        self.assertIsNone(score(self.c,1,self.flows,self.e,self.events))

    def test_oi(self):
        self.c['oi_after']='90'
        self.assertEqual(score(self.c,-1,self.e,self.e,self.events),[-1,1,1,0,0,0])

    def test_netting(self):
        p=sizes(1000,self.active,1,'pair_eth')
        self.assertAlmostEqual(sum(p),0)
        self.assertAlmostEqual(p[1],-100/3)
        self.assertAlmostEqual(sizes(1000,self.active,1,'pair_btc')[0],-100/3)

    def test_filters(self):
        self.assertAlmostEqual(sum(sizes(1000,self.active,1,'long')),200/3)
        self.assertAlmostEqual(sum(sizes(1000,self.active,1,'short')),-100/3)
        self.assertFalse(any(sizes(1000,self.active,-1,'eth_strong')))
        self.assertAlmostEqual(sizes(1000,self.active,1,'reference')[1],100/3)

    def test_funding(self):
        w=([],[10,12,16],[10]*13,self.events)
        self.assertAlmostEqual(window(w,12)[1][-1],.001)
        self.assertAlmostEqual(window(w,12)[2],1.2)
        with self.assertRaises(ValueError):
            window(w,96)
        self.events.pop()
        with self.assertRaises(ValueError):
            window(w,12)

    def test_cost_margin(self):
        m=np.ones((5,13))
        d=('x','early',12,1,self.active,(m,m*0,np.ones(5)))
        self.assertAlmostEqual(account([d],'switch',.001)[0]['net'],-.2)
        self.assertAlmostEqual(account([d],'switch',.002)[0]['net'],-.4)
        self.assertEqual(account([d],'switch',.002,['x'])[0]['n'],0)
        m[3,3]=35
        self.assertTrue(account([d],'switch',.001)[0]['liq'])
