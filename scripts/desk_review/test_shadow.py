import unittest
from decimal import Decimal as D
from fractions import Fraction as F
from check import example, audit
from shadow import preview
from replay import reconcile


class Desk(unittest.TestCase):
    def test_exact_limits(self):
        for capital, qty, loss in [(10000, '0.0161', '49.9905'), (9500.01, '0.0152', '47.196'),
                                   (9500, '0.0076', '23.598'), (9000.01, '0.0072', '22.356')]:
            r = preview(*example(capital))
            self.assertFalse(r['execution'])
            self.assertEqual(F(r['quantity']), F(qty))
            self.assertEqual(D(r['planned_risk']), D(loss))
        self.assertEqual(preview(*example(9000))['reason'], 'drawdown')

    def test_missing(self):
        for i in range(2):
            for k in example()[i]:
                pair = example()
                del pair[i][k]
                self.assertEqual(preview(*pair)['status'], 'blocked', k)

    def test_market(self):
        a, p = example()
        for field, value, reason in [
            ('quote_ms',9995000,'quote_age'), ('quote_ms',10000001,'quote_age'),
            ('heartbeat_ms',2800000,'heartbeat'), ('normal_spread',0.2,'spread'),
            ('normal_qty',0.005,'oversize'), ('stop',44000,'invalid_stop'),
            ('step', 1,'below_minimum'), ('cost_bp_per_side',-1,'invalid_market')]:
            self.assertEqual(preview(a, dict(p, **{field:value}))['reason'], reason)
        for v in (None, float('inf'), float('nan'), False, '1'):
            self.assertEqual(preview(a,dict(p,step=v))['status'],'blocked')

    def test_short(self):
        a,p = example()
        p.update(side='short',stop=47000)
        self.assertEqual(preview(a,p)['status'],'model_only')
        self.assertEqual(preview(a,dict(p, stop=44000))['reason'],'invalid_stop')

    def test_account(self):
        a,p = example(9800)
        self.assertEqual(preview(dict(a,day_start=10000),p)['reason'],'daily_loss')
        a,p = example(9400)
        self.assertEqual(preview(dict(a,week_start=10000),p)['reason'],'weekly_loss')
        a,p = example()
        for groups,reason in [({'btc':101},'group_risk'),({'btc':100,'eth':101},'portfolio_risk')]:
            changed = dict(a,group_risk=groups,open_risk=sum(groups.values()))
            self.assertEqual(preview(changed,p)['reason'],reason)
        self.assertEqual(preview(dict(a,stopped=None),p)['reason'],'stop')

    def test_notional(self):
        a,p=example()
        p.update(stop=43998,cost_bp_per_side=0,gap_per_unit=0,normal_qty=1)
        self.assertLessEqual(F(preview(a,p)['quantity'])*44000,10000)

    def test_batch(self):
        row = dict(source=1,kind='synthetic',rule='test',decision='hold',gap='open',finding='example')
        for problem in ([], [row,row], [dict(row,decision='promote')], [dict(row, gap=' ')],
                        [dict(row,source=i+1) for i in range(6)]):
            with self.assertRaises(ValueError):
                audit(problem)
        with self.assertRaises(ValueError):
            list(reconcile(b'{}'))
