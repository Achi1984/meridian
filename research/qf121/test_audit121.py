import unittest
from audit121 import MIN, FORWARD, classify, isolate, stats, reconcile, ARMS

B = FORWARD
C = B + 30*MIN


class Warnings(unittest.TestCase):
    def setUp(self):
        self.p = dict(start=B-60*MIN, side=1, entry=1, qty=4)
        self.t = dict(self.p, arm='WLD', clock='paper_receipt', entry_known=B-MIN,
                      exit_bar_ms=B, exit_known=C+1, reason='stop')
        self.e = dict(arm='WLD', position_side=1, bar=B, model_seen=B+MIN+5,
                      journal_seen=C+1, provisional=True, status='observed_before_receipt')
        self.slots = {i: dict(arms={'WLD': dict(position=self.p.copy(), events=[])})
                      for i in range(B-MIN, C, MIN)}
        self.event = dict(action='exit', at=B, side=1, reason='stop', provisional=True)
        self.slots[B+MIN]['arms']['WLD']['events'].append(self.event)

    def result(self, mark=0):
        return classify(self.e, self.slots, {('WLD', self.p['start']): self.t},
                        {'WLD': mark}, C+MIN)

    def test_confirmation_and_reason(self):
        self.assertEqual(self.result(), 'confirmed')
        self.event['reason'] = 'target'
        self.assertEqual(self.result(), 'reason_changed')
        self.slots[B]['arms']['WLD']['position']['qty'] = 5
        self.assertEqual(self.result(), 'unverified_position')

    def test_same_position_continues(self):
        self.e.update(status='unconfirmed', journal_seen=None)
        self.assertEqual(self.result(), 'conflict')
        self.t['exit_bar_ms'] = C
        self.assertEqual(self.result(), 'false_alarm')
        del self.t['exit_bar_ms'], self.t['exit_known']
        self.assertEqual(self.result(C-MIN), 'pending')
        self.assertEqual(self.result(C), 'false_alarm')

    def test_gaps_and_late(self):
        del self.slots[B]
        self.assertEqual(self.result(), 'incomplete')
        self.e.update(status='late_or_equal')
        self.assertEqual(self.result(), 'late_or_equal')
        self.e.update(provisional=False)
        self.assertEqual(self.result(), 'catchup')

    def test_missing_warning(self):
        self.e.update(model_seen=None, status='journal_only', provisional=None)
        self.slots[B+MIN]['arms']['WLD']['events'].clear()
        self.assertEqual(self.result(), 'missed_exit')
        del self.slots[C-MIN]
        self.assertEqual(self.result(), 'incomplete')

    def test_first_receipt(self):
        rows = [dict(ms=i, start=i, source='fixture', kind='provisional_model',
                     eligible_for_qf71=False, arms={a: dict(received=i+5, mark_ms=i,
                     boundary=B, events=[self.event] if a=='WLD' else []) for a in ARMS})
                for i in (B+2*MIN, B+MIN)]
        r = reconcile({}, rows, B, C)
        self.assertEqual(r['repeat_events'], 1)
        self.assertEqual([x['model_seen'] for x in r['events']], [B+MIN+5])

    def test_denominator(self):
        rows = [dict(status=k) for k in ('pending','incomplete','missed_exit')]
        self.assertIsNone(stats(rows)['false_fraction'])
        rows.extend(dict(status=k) for k in ('confirmed','reason_changed','false_alarm'))
        self.assertEqual(stats(rows)['false_fraction'], 1/3)

    def test_shared_depth(self):
        def event(arm):
            return dict(arm=arm, windows={h: dict(strict=dict(status='paired',
                        early={'asof':1}, late={'asof':2}, missed_profit=3))
                        for h in ('15m','30m')})
        a, b = map(event, ('ALGO-120','ALGO-240'))
        isolate([a])
        self.assertEqual(a['windows']['15m']['strict']['status'], 'paired')
        isolate([a,b])
        for e in (a,b):
            self.assertIsNone(e['windows']['15m']['strict']['missed_profit'])
