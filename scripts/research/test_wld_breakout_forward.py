from copy import deepcopy
import json
import unittest
from unittest.mock import patch

from wld_breakout_forward import run
from wld_gate_replay import CHANNEL, STEP, WARMUP, replay

START = 100 * STEP


def candle(ts, opening=100., high=101., low=99., close=100.):
    return [ts, opening, high, low, close, 1.]


class ForwardBreakout(unittest.TestCase):
    def setUp(self):
        self.bars = {t:candle(t) for t in range(START-WARMUP*STEP, START, STEP)}
        self.funding = {}
        def candles(begin, end):
            return [self.bars[t] for t in range(begin,end,STEP) if t in self.bars]
        def funding(begin,end,expected,*,symbol):
            self.assertEqual(symbol, 'WLD-USDT-SWAP')
            return {t:v for t,v in self.funding.items() if begin<=t<end}, []
        for name, effect in [('completed_bars', candles), ('settled_funding', funding)]:
            obj = patch('wld_breakout_forward.'+name, side_effect=effect)
            obj.start()
            self.addCleanup(obj.stop)

    def test_activation_retry_restart_and_realized_result_matches_history(self):
        rows = [candle(START,100,103,99,102),
                candle(START+STEP,102,103,101,102.2),
                candle(START+2*STEP,102,108.9,100.5,108.5),
                candle(START+3*STEP,108.5,109,108,108.5)]
        # Third bar is a target and a new breakout; fourth opens a new position.
        self.bars.update({r[0]:r for r in rows})
        self.funding[START+2*STEP] = (.001, 102.)
        admission = run(None, START-STEP+120_000)
        self.assertEqual(admission['start_ms'],START)
        self.assertEqual(admission['signals'],0)
        self.assertEqual(admission['forward_bars'],0)
        first = run(admission, START+2*STEP+60_000)
        held = first['accounts']['baseline']
        self.assertEqual(held['trades'],0)
        self.assertNotEqual(held['unrealized_net'],0)
        self.assertEqual(held['position']['entryAt'],START+STEP)
        second = run(json.loads(json.dumps(first)), START+4*STEP+60_000)
        self.assertEqual(run(second, START+4*STEP+120_000),second)
        self.assertEqual(second['forward_bars'],4)
        self.assertEqual(second['catchup_bars'],2)
        actual = second['accounts']['baseline']
        self.assertEqual(actual['trades'],1)
        self.assertIsNotNone(actual['position'])
        historical = replay(list(self.bars.values()),self.funding,START,START+4*STEP)['accounts']['baseline']
        for field in ('net','funding_paid','fees','slippage','exit_fill','entry_fill','reason'):
            self.assertEqual(actual['ledger'][0][field],historical['ledger'][0][field])
        self.assertEqual(actual['ledger'][0]['signal_observed_ms'],START+2*STEP+60_000)

    def test_batch_and_split_identical_money_but_mark_catchup(self):
        for i in range(6):
            row = candle(START+i*STEP, 100+i, 102+i, 99+i, 102+i)
            self.bars[row[0]] = row
        admission = run(None, START-1)
        batch = run(admission,START+6*STEP+1)
        split = deepcopy(admission)
        for i in range(7):
            split = run(split,START+i*STEP+1)
        for field in ('equity','net','fees','slippage','drawdown_pct','funding_paid','trades'):
            self.assertEqual(batch['accounts']['baseline'][field],split['accounts']['baseline'][field])
        self.assertEqual(batch['catchup_bars'],5)
        self.assertEqual(split['catchup_bars'],0)
        self.assertEqual(len(batch['bounds']),CHANNEL)

    def test_missing_bar_or_funding_rejects_batch_without_partial_mutation(self):
        admission = run(None,START-1)
        before = deepcopy(admission)
        with self.assertRaisesRegex(ValueError,'Incomplete WLD response'):
            run(admission, START+STEP+1)
        self.assertEqual(admission,before)
        self.bars[START] = candle(START)
        self.funding[START+1] = (.002,100.)
        with self.assertRaisesRegex(ValueError,'funding settlement'):
            run(admission,START+STEP+1)
        self.assertEqual(admission,before)


if __name__ == '__main__':
    unittest.main()
