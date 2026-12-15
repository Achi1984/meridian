import unittest

from macd_cross_paper import _position, _valuation
from wld_gate_replay import STEP, WARMUP, replay


START = WARMUP * STEP


def candle(ts, opening=100., high=101., low=99., close=100., volume=1.):
    return [ts, opening, high, low, close, volume]


def run(rows, funding=None):
    history = [candle(ts) for ts in range(0, START, STEP)]
    return replay(history + rows, funding or {}, START, START+len(rows)*STEP)


class WldGateReplay(unittest.TestCase):
    def test_prior_channel_and_volume_strict_fills_next_open(self):
        for vol, count in [(1., 0), (1.01, 1)]:
            out = run([candle(START, 100, 103, 99, 102, vol),
                       candle(START+STEP, 104, 106, 103, 105)])
            event = out['signals'][0]
            self.assertEqual(event['level'], 101)
            self.assertEqual(event['prior_volume_median'], 1)
            self.assertTrue(event['trend'])
            self.assertEqual(event['activity'], bool(count))
            self.assertEqual(out['accounts']['filtered']['trades'], count)
            base = out['accounts']['baseline']
            self.assertEqual(base['ledger'][0]['entry_ms'], START+STEP)
            self.assertEqual(base['ledger'][0]['reason'], 'window_end')
            self.assertAlmostEqual(base['net'], _valuation(_position(1,104,0),105)['netPnl'])
            self.assertEqual(base['winners_removed'], 1)
            self.assertAlmostEqual(base['net_ex_top3'], 0)
            self.assertEqual(out['signals'][-1]['baseline'], 'end_of_window')

    def test_short_ambiguity_stop_first_and_skip_entry_funding(self):
        rows = [candle(START, 100, 101, 95, 98, 3),
                candle(START+STEP, 98, 105, 89, 93)]
        out = run(rows, {START+STEP:(.01, 98)})
        trade = out['accounts']['baseline']['ledger'][0]
        self.assertEqual(trade['reason'], 'stop')
        self.assertEqual(trade['side'], -1)
        self.assertLess(trade['net'], 0)
        self.assertEqual(trade['funding_paid'], 0)
        self.assertEqual(out['accounts']['baseline']['winners_removed'], 0)
        self.assertEqual(out['accounts']['baseline']['net_ex_top3'], trade['net'])
        self.assertEqual(out['accounts']['filtered']['ledger'], out['accounts']['baseline']['ledger'])

    def test_funding_paid_before_gap_exit_in_both_directions(self):
        for side in (-1, 1):
            entry = 100+2*side
            exit_mid = 100-10*side
            rows = [candle(START,100,max(entry,100),min(entry,100),entry,3),
                    candle(START+STEP,entry,entry+0.1,entry-0.1,entry),
                    candle(START+2*STEP,exit_mid,exit_mid,exit_mid,exit_mid)]
            out = run(rows,{START+2*STEP:(.001,99)})
            t = out['accounts']['baseline']['ledger'][0]
            p = _position(side,entry,0)
            self.assertEqual(t['reason'], 'gap_stop')
            self.assertAlmostEqual(t['funding_paid'], side*.001*99*p['quantity'])
            self.assertAlmostEqual(t['net']+t['funding_paid'], _valuation(p,exit_mid)['netPnl'])

    def test_time_exit_after_48_completed_bars(self):
        rows = [candle(START,100,103,99,102,3)]
        rows += [candle(START+i*STEP,102,102.2,101.9,102) for i in range(1,50)]
        out = run(rows)
        trade = out['accounts']['filtered']['ledger'][0]
        self.assertEqual(trade['reason'], 'time')
        self.assertEqual(trade['exit_bar_ms'] - trade['entry_ms'], 48*STEP)

    def test_opposing_breakout_exits_even_when_new_side_rejected(self):
        bars = [candle(ts, 100, 100.1, 99.9, 100, 1) for ts in range(0, START, STEP)]
        bars += [candle(START, 100, 100.3, 99.9, 100.2, 2),
                 candle(START+STEP, 100.2, 100.2, 99.7, 99.8, .5),
                 candle(START+2*STEP, 99.8, 99.85, 99.75, 99.8, 1)]
        out = replay(bars, {}, START, START+3*STEP)
        a, b = out['accounts']['baseline'], out['accounts']['filtered']
        self.assertEqual((a['trades'], b['trades']), (2,1))
        self.assertEqual(b['ledger'][0]['reason'], 'opposing_breakout')
        self.assertEqual(b['ledger'][0], a['ledger'][0])
        self.assertEqual(out['rejected_baseline_net'], a['ledger'][1]['net'])

    def test_missing_bar_and_funding_rejected(self):
        with self.assertRaisesRegex(ValueError, 'Missing'):
            run([candle(START+STEP)])
        with self.assertRaisesRegex(ValueError, 'funding'):
            run([candle(START)], {START+1:(.01,100)})


if __name__ == '__main__':
    unittest.main()
