import copy
import math
import unittest

from macd_cross_paper import _position, _valuation
from macd_cross_replay import crossover_signals, WARMUP
from macd_ema200 import BAR, HOUR, PERIOD, advance, attribution, execute, initial, observe


def candle(ts, opening, close):
    return [ts, opening, max(opening, close), min(opening, close), close]


def warmed(start):
    state = initial(start)
    bars = [candle(ts, 100, 100) for ts in range(state['next_ms'], start, BAR)]
    advance(state, bars, {}, start)
    return state


class MatchedMACD(unittest.TestCase):
    def test_exact_crossover_and_closed_hour(self):
        start = PERIOD * HOUR
        s = warmed(start)
        bars = [candle(start+i*BAR, 100, 101+math.sin(i/2)*3) for i in range(50)]
        previous = [candle(ts, 100, 100) for ts in range(start-WARMUP*BAR, start, BAR)]
        for row in bars:
            advance(s, [row], {}, row[0]+BAR+1)
        self.assertEqual({e['signal_ms']: e['side'] for e in s['events'].values()},
                         crossover_signals(previous+bars))
        first = s['events'][str(start+BAR)]
        self.assertEqual(first['hour_ms'], start)
        self.assertEqual(first['ema'], 100)
        self.assertFalse(first['approved'])  # H1 is flat while 15m has risen.
        for e in s['events'].values():
            self.assertEqual(e['hour_ms'], e['signal_ms']//HOUR*HOUR)
            self.assertEqual(e['eligible_ms'], e['signal_ms'] + BAR)

    def test_completed_hour_can_change_vote_immediately(self):
        start = PERIOD * HOUR
        s = warmed(start)
        bars = [candle(start+i*BAR, 100, 100) for i in range(3)]
        bars.append(candle(start+3*BAR, 100, 110))
        advance(s, bars, {}, start+HOUR)
        event = s['events'][str(start+HOUR)]
        self.assertTrue(event['approved'])
        self.assertEqual(event['hour_ms'], start+HOUR)
        self.assertAlmostEqual(event['ema'], 100+20/201)

    def test_filter_exits_on_rejected_cross_and_shadow_funding(self):
        start = PERIOD * HOUR
        s = warmed(start)
        bullish = dict(close=110, ema=100, close_ms=start)
        observe(s, start+BAR, 1, start+BAR+1, bullish)
        execute(s, start+2*BAR, 100)
        observe(s, start+2*BAR, -1, start+2*BAR+1, bullish)
        execute(s, start+3*BAR, 102)
        rejected = s['events'][str(start+2*BAR)]
        self.assertIsNone(s['accounts']['filtered']['position'])
        self.assertEqual(rejected['filtered']['status'], 'rejected')
        self.assertEqual(attribution(s)['open_rejected'], 1)
        pos = _position(-1, 102, start+3*BAR)
        # Drive one real bar through the same advance path to test funding sign.
        s['next_ms'] = start+4*BAR
        row = candle(start+4*BAR, 101, 101)
        advance(s, [row], {row[0]: (.001, 101)}, row[0]+BAR)
        observe(s, start+5*BAR, 1, start+5*BAR, bullish)
        execute(s, start+6*BAR, 97)
        paid = -.001*101*pos['quantity']
        self.assertAlmostEqual(rejected['baseline']['funding_paid'], paid)
        expected = _valuation(pos, 97)['netPnl'] - paid
        self.assertAlmostEqual(rejected['baseline']['net'], expected)
        out = attribution(s)
        self.assertEqual(out['missed_winners'], 1)
        self.assertAlmostEqual(out['realized_net_delta'], -expected)

    def test_late_coalescing_and_retry_without_future_fill(self):
        start = PERIOD * HOUR
        s = warmed(start)
        bars = [candle(start+i*BAR, 100, 100+2*math.sin(1+i/2)) for i in range(50)]
        receipt = start + 50*BAR + 11
        advance(s, bars, {}, receipt)
        self.assertTrue(all(not a['position'] for a in s['accounts'].values()))
        self.assertEqual(s['missed_observation_bars'], 49)
        self.assertEqual(attribution(s)['superseded_signals'], len(s['events'])-1)
        saved = copy.deepcopy(s)
        advance(s, bars, {}, receipt)
        self.assertEqual(s, saved)
        eligible = start+51*BAR
        follow = [candle(eligible-BAR, 100, 100), candle(eligible, 100, 100)]
        advance(s, follow, {}, eligible+BAR+1)
        self.assertEqual(s['accounts']['baseline']['position']['entryAt'], eligible)

    def test_distinct_eligible_opens_are_retained(self):
        start = PERIOD * HOUR
        s = warmed(start)
        hour = dict(close=110, ema=100, close_ms=start)
        for i, side in [(1, 1), (2, -1)]:
            observe(s, start+i*BAR, side, start+i*BAR+1, hour)
        execute(s, start+2*BAR, 90)
        execute(s, start+3*BAR, 80)
        self.assertEqual(s['accounts']['baseline']['trades'], 1)
        self.assertIsNone(s['accounts']['filtered']['position'])

    def test_repeated_rejected_side_opens_independent_shadows(self):
        start = PERIOD * HOUR
        s = warmed(start)
        hour = dict(close=90, ema=100, close_ms=start)
        for i, side, fill_price in [(1, 1, 100), (3, 1, 102), (5, -1, 103)]:
            observe(s, start+i*BAR, side, start+i*BAR+1, hour)
            execute(s, start+(i+1)*BAR, fill_price)
        a = attribution(s)
        self.assertEqual(a['closed_rejected'], 2)
        self.assertEqual(a['rejected_no_new_trade'], 1)
        self.assertEqual(s['accounts']['baseline']['trades'], 1)
        self.assertNotAlmostEqual(a['rejected_net'], -a['realized_net_delta'])
        self.assertEqual(s['shadows'], {})

    def test_gap_and_unclosed_input_refused(self):
        s = warmed(201*HOUR)
        for row in (candle(s['next_ms']+BAR, 100, 100), candle(s['next_ms'], 100, 100)):
            with self.assertRaises(ValueError):
                advance(s, [row], {}, s['next_ms'])


if __name__ == '__main__':
    unittest.main()
