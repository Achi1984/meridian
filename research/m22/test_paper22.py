import unittest
from paper22 import BAR,LOCK,START,metrics,reconcile


class ExecutionTest(unittest.TestCase):
    def setUp(self):
        self.state=dict(market='ALGO-USDT-SWAP',version='V12.67',minutes=240,initial=1000,
                        live=False,mode='paper',position=None,start=START,
                        observed_until=START+17*BAR,next=START+17*BAR,
                        closed=1,cash=998.5,equity=998.5,net=-1.5)
        buy=dict(action='entry',at=START,entry=1.,qty=1000.,entry_fee=.7,funding=0.)
        fixed=dict(exit_time=START+16*BAR,price=1.,cost=1.4,funding=.1,net=-1.5,stress=-2.9)
        sell=dict(buy,action='exit',exit_time=START+16*BAR,price=1.,gross=0.,exit_fee=.7,
                  funding=.1,net=-1.5,alternatives=dict(fixed=fixed))
        self.events=[buy,sell]

    def test_paired(self):
        rows=reconcile(self.state,self.events[::-1])
        self.assertAlmostEqual(metrics(rows,1)['net'],-1.5)
        self.assertAlmostEqual(metrics(rows,2)['net'],-2.9)

    def test_pairing(self):
        for rows in [self.events[:1],self.events*2,[]]:
            with self.assertRaises(ValueError):
                reconcile(self.state,rows)

    def test_lock(self):
        for state in [dict(self.state,next=LOCK,observed_until=LOCK),dict(self.state,live=True)]:
            with self.assertRaises(ValueError):
                reconcile(state,self.events)

    def test_bad_fill(self):
        for field in ('net','price','exit_time','qty','funding'):
            with self.assertRaises(ValueError):
                reconcile(self.state,[self.events[0],dict(self.events[1],**{field:0})])

    def test_shadow(self):
        self.events[1]['alternatives']['fixed']['price']=1.001
        with self.assertRaises(ValueError):
            reconcile(self.state,self.events)

    def test_recap(self):
        m=metrics([(1.,.5,0),(1.,2.,0)],2)
        self.assertAlmostEqual(m['ex3'],-502.1)
        self.assertAlmostEqual(m['net'],-502.1+497.9*(1-.0014*3))
