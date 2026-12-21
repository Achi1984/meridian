import unittest
from board import build,render
from rejected import group

T=1797811200000
NOW=T+30000000


def row(coin='ETH',net=3,stress=2):
    return dict(coin=coin,signal=T,status='closed_modeled',net_usdt=net,
                stress_usdt=stress,reason='marketable')


class RejectedTest(unittest.TestCase):
    def test_income_and_loss_separated(self):
        r=group([row(),row('BTC',-4,-6),dict(row('ALT'),reason='volume')],NOW,True)
        self.assertEqual((r['foregone_positive_usdt'],r['avoided_loss_usdt'],
                          r['delta_usdt'],r['stress_delta_usdt']), (3,4,-1,-4))
        self.assertEqual(r['valued'],2)

    def test_incomplete_is_not_break_even(self):
        r=group([dict(row(),status='unknown'),dict(row('SOL',0,0),status='no_fill'),
                 row('BTC',None,None),row('X',1,2)],NOW,True)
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

    def test_independent_only(self):
        obs=dict(version='V12.136',source='independent_shadow',observed_until=T,
                 rows=[row()],missed=1)
        data=dict(bundle={},events=[])
        d=build(data,obs,NOW)
        self.assertIn('veraltet',render(d))
        self.assertFalse(d['shadow']['fresh'])
        obs['source']='original'
        self.assertRaises(ValueError,build,data,obs,NOW)
