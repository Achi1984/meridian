import unittest
from paper51 import BAR,LOCK,reconcile


class ReconcileTests(unittest.TestCase):
    def setUp(self):
        self.name='v12-algo-120'
        self.s=dict(market='ALGO-USDT-SWAP',minutes=120,mode='paper',live=False,
                    initial=1000,position=None,start=BAR,observed_until=10*BAR,
                    next=10*BAR,closed=1,cash=998.7,net=-1.3,equity=998.7)
        self.a=dict(action='entry',at=BAR,entry=2.,entry_fee=.7,qty=500.,funding=0.)
        self.b=dict(self.a,action='exit',exit_time=9*BAR,price=2.,exit_fee=.7,gross=0.,
                    funding=-.1,net=-1.3)

    def test_credit(self):
        r,keys=reconcile(self.name,self.s,[self.b,self.a])
        self.assertAlmostEqual(r['fee'],1.4)
        self.assertAlmostEqual(r['net'],-1.3)
        self.assertAlmostEqual(r['double'],-2.7)
        self.assertEqual(keys,{('algo',BAR)})

    def test_ledger(self):
        for field in ('qty','entry_fee','entry','funding','exit_fee','price','net','gross','exit_time'):
            with self.subTest(field=field),self.assertRaises(ValueError):
                reconcile(self.name,self.s,[self.a,dict(self.b,**{field:self.b[field]+1})])

    def test_coverage(self):
        for tape in ([],[self.a],[self.b],[self.a,self.a,self.b],
                     [self.a,self.b,dict(self.b,action='other')]):
            with self.assertRaises(ValueError):
                reconcile(self.name,self.s,tape)

    def test_scope(self):
        for patch in (dict(live=True),dict(observed_until=LOCK,next=LOCK),
                      dict(minutes=60),dict(market='BTC-USDT-SWAP'),dict(position={}),
                      dict(equity=998.),dict(closed=2)):
            with self.assertRaises(ValueError):
                reconcile(self.name,dict(self.s,**patch),[self.a,self.b])

    def test_no_overlap(self):
        later=[dict(self.a,at=2*BAR),dict(self.b,at=2*BAR,exit_time=10*BAR)]
        s=dict(self.s,observed_until=11*BAR,next=11*BAR,closed=2)
        with self.assertRaisesRegex(ValueError,'overlap'):
            reconcile(self.name,s,[self.a,self.b,*later])
