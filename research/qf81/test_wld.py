from copy import deepcopy
import unittest
from wld import CHANNEL, HOLD, RULES, STEP, project

T = 1000*STEP


def seed(signal=None, held=False):
    p = None
    if held:
        p = dict(side=1, entryAt=T-STEP, entryMid=100., entryFill=100.05,
                 stop=100.05*.98, target=100.05*1.06, quantity=100/100.05)
    return dict(schema=1, rules=RULES.copy(), instrument='WLD-USDT-SWAP',
                mode='forward_paper', orders_placed=False, start_ms=T-2*HOLD,
                next_ms=T, observed_ms=T+1, bounds=[[101, 99]]*CHANNEL,
                pending=dict(signal_ms=T, side=signal, approved=True) if signal else None,
                accounts={'baseline': dict(position=p)})


def bar(t=T, opening=100., high=101., low=99., close=100., confirmed=False):
    return [t, opening, high, low, close, 500., confirmed]


class TestWLD(unittest.TestCase):
    def test_strict_channel_and_next_open(self):
        for close, side in [(101., 0), (102., 1), (99., 0), (98., -1)]:
            first = bar(high=103., low=97., close=close, confirmed=True)
            self.assertEqual(project(seed(), [first]), (None, []))
            p, events = project(seed(), [first, bar(T+STEP)])
            if not side:
                self.assertEqual((p, events), (None, []))
                continue
            self.assertEqual(p['side'], side)
            self.assertEqual(p['start'], T+STEP)
            self.assertAlmostEqual(p['entry'], 100*(1+side*.0005))
            self.assertAlmostEqual(p['entry']*p['qty'], 100)
            self.assertTrue(events[0]['provisional'])

    def test_stop_first_and_no_seed_mutation(self):
        for side in (-1, 1):
            s = seed(side)
            prior = deepcopy(s)
            p, events = project(s, [bar(high=110., low=90.)])
            self.assertIsNone(p)
            self.assertEqual([x['action'] for x in events], ['entry', 'exit'])
            self.assertEqual(events[1]['reason'], 'stop')
            self.assertEqual(s, prior)

    def test_reversal(self):
        p, events = project(seed(-1, True), [bar(high=104.)])
        self.assertIsNone(p)
        self.assertEqual([x.get('reason') for x in events], ['opposing_breakout', None, 'stop'])

    def test_gap_before_signal_and_no_same_side_reentry(self):
        p, events = project(seed(1, True), [bar(opening=96., low=95., confirmed=True)])
        self.assertIsNone(p)
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0]['reason'], 'gap_stop')
        self.assertFalse(events[0]['provisional'])

    def test_holding_limit(self):
        s = seed(held=True)
        s['accounts']['baseline']['position']['entryAt'] = T-HOLD
        self.assertEqual(project(s, [bar()])[1][0]['reason'], 'time')
        self.assertEqual(project(seed(held=True), [bar(high=107.)])[1][0]['reason'], 'target')

    def test_bad_series_or_rules(self):
        for rows in [[], [bar(T+STEP)], [bar(), bar(T+STEP)], [bar(high=float('nan'))]]:
            with self.assertRaises(ValueError):
                project(seed(), rows)
        s = seed()
        s['rules']['target_pct'] = 7.
        with self.assertRaises(ValueError):
            project(s, [bar()])
