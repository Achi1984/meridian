import unittest
from reserve import CAP, compare, guard
from audit101 import execute,timeliness
from test_depth import row,T


def req(arm='ALGO-120',t=1,n=60,until=10):
    return dict(arm=arm,start=t,G=n,until=until)


def trade(t=T):
    return dict(arm='WLD',start=t,entry=100.,qty=1.,side=1,
                entry_known=t+2,exit_known=t+120002,known=t+120002,
                exit_bar_ms=t+60000,end=t+120000,exit=100.,net=-1.,fees=1.,funding=0.,slippage=0.)


class Guard(unittest.TestCase):
    def test_exact_release(self):
        ds,peak=guard([req('WLD'),req('WLD',10),req('WLD',11,until=None)])
        self.assertEqual([x['reserved'] for x in ds],[60,0,60])
        self.assertEqual(peak,60)

    def test_one_lot_until_final_release(self):
        ds,_=guard([req(),req('ALGO-240',until=20),req(t=12,until=25),req(t=21,until=None)])
        self.assertEqual(ds[0]['lot'],ds[1]['lot'])
        self.assertEqual(ds[2]['status'],'pending_same_asset')
        self.assertEqual(ds[3]['reserved'],60)

    def test_missing_confirmation(self):
        ds,_=guard([req(until=None),req('ALGO-240',10**9,until=None)])
        self.assertEqual(ds[1]['reserved'],0.)
        with self.assertRaises(ValueError):
            compare([dict(trade(),exit_known=None)],{})

    def test_batch_cap(self):
        batch=[req(n=100),req('ALGO-240',n=50),req('WLD',n=100)]
        ds,peak=guard(batch)
        self.assertEqual(guard(batch[::-1])[0],ds)
        self.assertAlmostEqual(peak,CAP)
        self.assertAlmostEqual(ds[0]['reserved'],2*ds[1]['reserved'])
        self.assertEqual(guard([req(n=CAP),req('WLD',t=2)])[0][1]['status'],'budget_full')

    def test_no_duplicate_release(self):
        x=trade()
        self.assertEqual(compare([x,x.copy()],{})['duplicates'],1)
        with self.assertRaises(ValueError):
            compare([x,dict(x,net=0)],{})
        with self.assertRaises(ValueError):
            guard([req(),req()])

    def test_timing(self):
        x=trade()
        self.assertEqual(timeliness(x),'before_exit_bar')
        self.assertEqual(timeliness(dict(x,entry_known=x['exit_bar_ms'])),'inside_exit_bar')
        self.assertEqual(timeliness(dict(x,entry_known=x['end'])),'ended')

    def test_first_post_receipt_only(self):
        earlier=row(delay=1)
        after=row(delay=5)
        after.update(start=T+3,source='later')
        for r in (earlier,after):
            r.setdefault('source','early')
        result=execute([trade()],{},{},[after,earlier])
        d=result['decisions'][0]
        self.assertEqual(d['entry_book']['contracts'],1)
        self.assertEqual(d['exit_book']['status'],'no_book')
        self.assertEqual(result['quoted_roundtrips'],0)

    def test_shared_depth(self):
        x=dict(trade(),arm='ALGO-120',qty=10.)
        y=dict(x,arm='ALGO-240')
        a=execute([x,y],{},{},[])
        self.assertEqual([d['entry_book']['status'] for d in a['decisions']],
                         ['shared_book_unresolved']*2)

    def test_unknown_is_not_executable(self):
        a=execute([trade()],{},{},[])
        self.assertEqual(a['decisions'][0]['entry_book']['status'],'no_book')
        self.assertIsNone(a['exchange_fills'])
        self.assertIsNone(a['verified_return'])
