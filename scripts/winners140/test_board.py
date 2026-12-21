import unittest
from board import build,render
from rejected import group

T=1797811200000
NOW=T+30000000


def row(coin='ETH',net=3,stress=2.0979):
    return dict(coin=coin,signal=T,status='closed_modeled',net_usdt=net,
                stress_usdt=stress,reason='marketable',source='independent_shadow',
                decision_sha256='a'*64,tape_sha256='b'*64,
                first_fill_ms=T+2000,exit_ms=T+28800001,
                entry_notional_usdt=1000,exit_notional_usdt=1000+net,
                fees_usdt=.2+.0007*(1000+net),funding_paid_usdt=-.2-.0007*(1000+net),
                funding_mark='settlement_minute_open_proxy')


class RejectedTest(unittest.TestCase):
    def test_income_and_loss_separated(self):
        r=group([row(),row('BTC',-4,-4.8972),dict(row('ALT'),reason='volume')],NOW,True)
        self.assertEqual((r['foregone_positive_usdt'],r['avoided_loss_usdt'],
                          r['delta_usdt']), (3,4,-1))
        self.assertAlmostEqual(r['stress_delta_usdt'],-2.7993)
        self.assertEqual(r['valued'],2)

    def test_incomplete_is_not_break_even(self):
        r=group([dict(row(),status='unknown'),dict(row('SOL',0,0),status='no_fill'),
                 dict(row('BTC'),net_usdt=None,stress_usdt=None),row('X',1,2)],NOW,True)
        self.assertEqual(r['excluded'],dict(unvalued_or_pending=3,no_fill=1))
        self.assertIsNone(r['delta_usdt'])
        self.assertIsNone(group([row()],T+1000,True)['delta_usdt'])

    def test_original_cannot_borrow_shadow_results(self):
        r=group([dict(row(),action='blocked')],NOW)
        self.assertIsNone(r['delta_usdt'])
        self.assertRaises(ValueError,group,[row(),row()],NOW,True)

    def test_missing_and_degraded(self):
        d=build(dict(bundle={},events=[]),None,NOW)
        self.assertEqual(d['counts'],{'missing':25})
        d['capture_failed']=True
        view=render(d)
        self.assertIn('Datenabruf fehlgeschlagen',view)
        self.assertIn('keine',view)
        self.assertEqual(view.count('/state.json)'),25)

    def test_untrusted_or_unreconciled_rows(self):
        for change in (dict(source='original'),dict(tape_sha256=None),dict(fees_usdt=0),
                       dict(net_usdt=12),dict(first_fill_ms=T),dict(exit_ms=T+30000000)):
            self.assertIsNone(group([dict(row(),**change)],NOW,True,T)['delta_usdt'])
        self.assertIsNone(group([row()],NOW,True,T-900000)['delta_usdt'])

    def test_independent_only(self):
        obs=dict(version='V12.136',source='independent_shadow',observed_until=T,
                 rows=[row()],missed=1)
        data=dict(bundle={},events=[])
        d=build(data,obs,NOW)
        self.assertIn('veraltet',render(d))
        self.assertFalse(d['shadow']['fresh'])
        obs['source']='original'
        self.assertRaises(ValueError,build,data,obs,NOW)
