import unittest
from other51 import LOCK,HOLD,stamp,calc,summary,basket,orders,volume


class Accounting(unittest.TestCase):
    def test_signed_short(self):
        p=dict(side=-1,entry=100,qty=2,gross=2,cost=.3184,net=1.5816)
        row=calc(p,99,-.1)
        self.assertAlmostEqual(summary([row],0,1001.5816,1000)['stress'],1.2632)
        with self.assertRaises(ValueError):
            calc(p,99,.1)

    def test_lock(self):
        for t in (0,LOCK,LOCK+1):
            with self.assertRaises(ValueError):
                stamp(t)

    def test_basket(self):
        s=dict(mode='corr',live=False,role='paper',positions={},minutes=480,
               start=1,observed_until=HOLD+2,closed=1,initial=1000,equity=999.76,
               cash=999.76,cost=.14,net=-.24,funding=.1,equity_stress=999.62)
        p=dict(action='entry',at=2,coin='X',entry=1.,qty=100,amount=100,entry_fee=.07)
        x=dict(action='exit',at=2,coin='X',entry=1.,amount=100,price=1.,
               funding=.1,cost=.14,net=-.24,stress=-.38,exit_time=HOLD+2)
        self.assertAlmostEqual(basket(s,[x,p])['stress'],-.38)
        for events in ([x],[x,x,p],[x,dict(p,entry_fee=0)]):
            with self.assertRaises(ValueError):
                basket(s,events)

    def test_maker_sequence(self):
        o=dict(coin='X',signal=5,exchange_ms=9,at=10,lots=2,lot=1,limit=1)
        p=dict(o,action='post')
        f=dict(action='fill',coin='X',order=o,qty=1,amount=1,at=20)
        self.assertAlmostEqual(orders(dict(orders=1),[p,f])['median_first_fill_sec'],.01)
        for events in ([f],[p,p,f],[dict(p,limit=2),f]):
            with self.assertRaises(ValueError):
                orders(dict(orders=1),events)

    def test_ask_and_age(self):
        book=dict(status='ok',observed=5,book_ts=4,bid=99,ask=100)
        p=dict(coin='X',signal=1,at=5,source='volume',marked=6,book=book,entry=100,
               side=1,price=100,qty=1,gross=0,cost=.16,net=-.16,funding=0.)
        d=dict(version='V12.176',initial=1000,markets={},journal=[p])
        totals=dict(open=0,closed=1,equity=999.84,net=-.16,realized=-.16,
                    costs=.16,funding=0.,stress=-.32)
        s=dict(volume=d,totals=dict(volume=totals),cutoff=6,updated=7)
        self.assertEqual(volume(s,'volume')['book_age_ms'],1)
        book['ask']=101
        with self.assertRaises(ValueError):
            volume(s,'volume')
