import unittest
from audit import CUTOFF, analyze, common


class AuditTest(unittest.TestCase):
    def setUp(self):
        self.s=dict(initial=1000,equity=998.6,net=-1.4,closed=1,market='X',live=False,
                    start=1,mode='paper',position=None,observed_until=3600010)
        self.e=dict(action='exit',at=5,exit_time=3600005,entry=100,price=100,
                    entry_fee=.7,exit_fee=.7,funding=0,net=-1.4,qty=10)

    def test_loss(self):
        a=analyze(self.s,[self.e])
        self.assertEqual(a['without_best'],-1.4)
        self.assertEqual(a['double_fees'],-2.8)
        self.assertEqual(common({'a':a,'b':a},['a','b'])['times'],[5])

    def test_refuse(self):
        for change in (dict(observed_until=CUTOFF),dict(live=True),dict(equity=998),dict(closed=0)):
            with self.assertRaises(ValueError):
                analyze(dict(self.s,**change),[self.e])
        for rows in ([],[self.e,self.e],[dict(self.e,exit_time=CUTOFF)],[dict(self.e,net=-1)]):
            with self.assertRaises(ValueError):
                analyze(self.s,rows)

    def test_open(self):
        p=dict(at=1,entry=100,qty=10,entry_fee=.7,funding=-.1)
        a=analyze(dict(self.s,closed=0,position=p,mark=100,net=0,equity=998.7),[])
        self.assertAlmostEqual(a['open_net'],-1.3)

    def test_variants(self):
        v=dict(fixed=dict(net=-1.4),partial=dict(net=0))
        e=dict(self.e,paired=v,alternatives=v)
        d=analyze(self.s,[e])['trades'][0]['delta']
        self.assertEqual(d['paired']['partial'],1.4)
        self.assertEqual(d['alternatives']['partial'],1.4)
        small=dict(self.e,qty=5,net=-.7,entry_fee=.35,exit_fee=.35,shadow=v)
        s=dict(self.s,net=-.7,equity=999.3)
        self.assertEqual(analyze(s,[small])['trades'][0]['delta']['shadow']['partial'],.7)
        with self.assertRaises(ValueError):
            analyze(s,[dict(small,alternatives=v)])
