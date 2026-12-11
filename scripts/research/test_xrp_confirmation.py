import copy
import unittest

from xrp_confirmation import DAY, STEP, advance, initial


def candle(ts, opening=100., high=101., low=99., close=100.):
    return [ts, opening, high, low, close]


def warmed():
    s = initial(DAY)
    advance(s, [candle(ts) for ts in range(0, DAY, STEP)], {})
    return s


class PairedConfirmation(unittest.TestCase):
    def test_long_next_open_same_level_and_retry(self):
        s = warmed()
        bars = [candle(DAY, 100, 103, 100, 102)]
        bars += [candle(DAY + i*STEP, 102, 103, 101, 102) for i in range(1, 8)]
        advance(s, bars, {})
        event = s['events'][f'{DAY}:long']
        self.assertEqual(event['level'], 101)
        self.assertEqual(event['30m']['entry_ms'], DAY + STEP)
        self.assertEqual(event['4h']['status'], 'pending')
        # A is already open for settlement, B enters after the event.
        ts = DAY + 8 * STEP
        advance(s, [candle(ts, 102, 114, 100, 110)], {ts: (.001, 102)})
        self.assertEqual(event['4h']['entry_ms'], ts)
        self.assertGreater(s['accounts']['30m']['funding'], 0)
        self.assertEqual(s['accounts']['4h']['funding'], 0)
        for arm in ('30m', '4h'):
            self.assertEqual(event[arm]['reason'], 'target')
            self.assertLess(event[arm]['net'], 30.)
            self.assertAlmostEqual(event[arm]['net'], s['accounts'][arm]['cash'] - 1000)
        self.assertLess(event['30m']['net'], event['4h']['net'])
        snapshot = copy.deepcopy(s)
        advance(s, bars, {})
        self.assertEqual(s, snapshot)

    def test_short_stop_first_and_skip_failed_confirmation(self):
        s = warmed()
        bars = [candle(DAY, 100, 100, 97, 98),
                candle(DAY + STEP, 98, 102, 90, 100)]
        bars += [candle(DAY + i*STEP) for i in range(2, 48)]
        advance(s, bars, {})
        event = s['events'][f'{DAY}:short']
        self.assertEqual(event['30m']['reason'], 'stop')
        self.assertAlmostEqual(event['30m']['net'], -10)
        self.assertEqual(event['4h']['status'], 'unconfirmed')
        self.assertAlmostEqual(s['accounts']['30m']['drawdown_pct'], 1)
        self.assertEqual(len(s['events']), 1)

    def test_gap_respects_worse_opening_and_missing_bars_fail(self):
        s = warmed()
        bars = [candle(DAY, 100, 103, 100, 102), candle(DAY+STEP, 102, 103, 101, 102),
                candle(DAY+2*STEP, 90, 93, 88, 91)]
        advance(s, bars, {})
        leg = s['events'][f'{DAY}:long']['30m']
        self.assertEqual(leg['reason'], 'gap_stop')
        self.assertLess(leg['net'], -10)
        with self.assertRaisesRegex(ValueError, 'Missing candle'):
            advance(s, [candle(DAY + 4*STEP)], {})

    def test_gap_above_target_does_not_inflate_equity_peak(self):
        s = warmed()
        bars = [candle(DAY, 100, 103, 100, 102), candle(DAY+STEP, 102, 103, 101, 102),
                candle(DAY+2*STEP, 150, 151, 149, 150)]
        advance(s, bars, {})
        account = s['accounts']['30m']
        self.assertEqual(s['events'][f'{DAY}:long']['30m']['reason'], 'target')
        self.assertLess(account['peak'] - account['cash'], 1)
        self.assertLess(account['drawdown_pct'], 1)

    def test_warmup_and_funding_validation(self):
        s = initial(DAY + 7 * STEP)
        advance(s, [candle(t) for t in range(0, DAY + 7 * STEP, STEP)], {})
        self.assertFalse(s['events'])
        with self.assertRaisesRegex(ValueError, 'funding boundary'):
            advance(s, [], {DAY + 61_000: (.001, 102)})


if __name__ == '__main__':
    unittest.main()
