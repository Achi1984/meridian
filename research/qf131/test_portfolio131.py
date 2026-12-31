import unittest
from portfolio131 import first_warnings, impact, section, MIN
from test_availability import model


def event(t, delta=2, status='confirmed', arm='WLD', start=0):
    e = dict(arm=arm, bar=t, model_seen=t+1, provisional=True, position_side=1,
             status=status, position_start=start, reserved=10, phase='technical')
    if status != 'incomplete':
        row = dict(status='paired', net_delta=delta, early_net=(delta or 0)-1, late_net=-1,
                   missed_profit=0, loss_avoided=1)
        if delta is None:
            row = dict(status='unavailable')
        e['windows'] = {h:{m:row for m in ('strict','diagnostic')}
                        for h in ('journal','15m','30m','60m')}
    return e


class Portfolio(unittest.TestCase):
    def select(self, rows, amount=10):
        sizes = {(e['arm'],e['position_start']):amount for e in rows}
        first_warnings(rows, {k:dict(side=1) for k in sizes}, sizes)
        return impact(rows, True, 'journal', 'strict')

    def test_false_alarm_locks_first(self):
        a,b = event(1,-2,'false_alarm'),event(2,7)
        self.assertEqual(self.select([b,a])['complete_delta'], -2)
        self.assertEqual(b['selection'], 'repeat')

    def test_missing_first_never_replaced(self):
        for a in [event(1,None),event(1,status='incomplete')]:
            b = event(2,7)
            self.assertIsNone(self.select([a,b])['paired_delta'])
            self.assertEqual(b['selection'], 'repeat')

    def test_no_budget(self):
        e = event(1)
        self.assertIsNone(self.select([e],0)['complete_delta'])
        self.assertEqual(e['selection'], 'no_budget')
        with self.assertRaises(ValueError):
            self.select([event(1)],9)

    def test_partial_and_full(self):
        for delta, expected in ((None,None),(-1,1)):
            rows = [event(1),event(1,delta,arm='ALGO-120')]
            r = self.select(rows)
            self.assertEqual(r['paired_delta'], 2 if delta is None else 1)
            self.assertEqual(r['complete_delta'], expected)

    def test_missing_minutes_block_total(self):
        rows = [event(0)]
        self.select(rows)
        for minutes, expected in (([],None),([model(0)],2)):
            s = section(dict(exits=rows),minutes,[],'technical',0,MIN)
            self.assertEqual(s['portfolio_delta'],expected)

    def test_unassigned(self):
        a = event(0)
        first_warnings([a], {}, {})
        self.assertEqual(a['selection'], 'unassigned')
        self.assertIsNone(impact([a], True, 'journal', 'strict')['complete_delta'])
