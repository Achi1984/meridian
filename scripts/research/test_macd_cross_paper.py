import copy
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import macd_cross_replay
from macd_cross_paper import (
    BAR, FORWARD_BARS, WARMUP, advance, initialize, load_state, save_state,
)


def candle(stamp, opening, close):
    return [stamp, opening, max(opening, close), min(opening, close), close, "0", "0", "1"]


def warmup(start):
    rows = {}
    for index in range(WARMUP):
        stamp = start - (WARMUP - index) * BAR
        close = 100 + index * 0.01
        rows[stamp] = candle(stamp, close, close)
    return rows


class MacdCrossPaperTest(unittest.TestCase):
    def test_confirms_cross_at_close_and_enters_next_bar_both_directions(self):
        start = 2_000_000_000_000 // BAR * BAR
        state = initialize(warmup(start), start)
        rows = {}
        prices = [100, 110, 120, 110, 100, 90, 100, 110, 120]
        previous = 100
        for index, close in enumerate(prices):
            stamp = start + index * BAR
            rows[stamp] = candle(stamp, previous, close)
            previous = close

        report = advance(state, rows, start + len(prices) * BAR)
        result = report["comparison"]["crossover"]
        self.assertGreater(result["longSignals"], 0)
        self.assertGreater(result["shortSignals"], 0)
        self.assertGreater(result["longTrades"], 0)
        self.assertGreater(result["shortTrades"], 0)
        self.assertTrue(all(trade["entryAt"] == trade["signalCloseAt"] for trade in result["trades"]))
        self.assertTrue(all(trade["entryAt"] < trade["exitAt"] for trade in result["trades"]))
        for trade in result["trades"]:
            self.assertAlmostEqual(
                trade["netPnl"],
                trade["grossPnl"] + trade["impactPnl"] - trade["fees"],
            )

    def test_restart_and_repeated_bars_are_idempotent(self):
        start = 2_000_000_000_000 // BAR * BAR
        state = initialize(warmup(start), start)
        rows = {
            start: candle(start, 100, 101),
            start + BAR: candle(start + BAR, 101, 102),
        }
        first = advance(state, rows, start + 2 * BAR)
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "forward.json"
            save_state(path, state)
            restored = load_state(path)
        before_repeat = copy.deepcopy(restored)
        repeated = advance(restored, rows, start + 2 * BAR)
        self.assertEqual(repeated, first)
        self.assertEqual(restored, before_repeat)
        self.assertEqual(len(restored["bars"]), WARMUP + 2)

    def test_missing_bar_blocks_later_bars_and_reports_gap(self):
        start = 2_000_000_000_000 // BAR * BAR
        state = initialize(warmup(start), start)
        rows = {
            start: candle(start, 100, 101),
            start + 2 * BAR: candle(start + 2 * BAR, 102, 103),
        }
        report = advance(state, rows, start + 3 * BAR)
        self.assertEqual(report["status"], "blocked_missing_bar")
        self.assertEqual(report["firstMissingBar"], start + BAR)
        self.assertEqual(report["missingBarCount"], 1)
        self.assertEqual(report["processedEndExclusive"], start + BAR)
        self.assertEqual(report["comparison"]["crossover"]["barCount"], 1)
        recovered = advance(
            state,
            {
                start + BAR: candle(start + BAR, 101, 102),
                start + 2 * BAR: candle(start + 2 * BAR, 102, 103),
            },
            start + 3 * BAR,
        )
        self.assertEqual(recovered["status"], "collecting")
        self.assertEqual(recovered["missingBarCount"], 0)
        self.assertEqual(recovered["processedEndExclusive"], start + 3 * BAR)

    def test_fixed_exposure_costs_baseline_and_net_pnl(self):
        start = 2_000_000_000_000 // BAR * BAR
        state = initialize(warmup(start), start)
        rows = {
            start: candle(start, 100, 100),
            start + BAR: candle(start + BAR, 100, 110),
        }
        report = advance(state, rows, start + 2 * BAR)
        baseline = report["comparison"]["baseline"]
        self.assertEqual(baseline["barCount"], 2)
        self.assertEqual(baseline["exposure"], "long")
        self.assertGreater(baseline["fees"], 0)
        self.assertAlmostEqual(
            baseline["netPnl"],
            baseline["grossPnl"] + baseline["impactPnl"] - baseline["fees"],
        )
        self.assertFalse(report["ordersPlaced"])
        self.assertFalse(report["replayResultsIncluded"])

    def test_warmup_must_be_contiguous(self):
        start = 2_000_000_000_000 // BAR * BAR
        rows = warmup(start)
        del rows[start - BAR]
        with self.assertRaisesRegex(ValueError, "contiguous MACD warmup"):
            initialize(rows, start)

    def test_replay_rejects_missing_bars_and_crossovers_reject_gaps(self):
        end = 2_000_000_000_000 // BAR * BAR
        start = end - 7 * 96 * BAR - WARMUP * BAR
        with patch.object(macd_cross_replay, "history", return_value={}):
            with self.assertRaisesRegex(ValueError, "missing MACD bar"):
                macd_cross_replay.replay(end)
        bars = [
            candle(start, 100, 100),
            candle(start + 2 * BAR, 100, 101),
        ]
        with self.assertRaisesRegex(ValueError, "non-contiguous MACD bars"):
            macd_cross_replay.crossover_signals(bars)

    def test_forward_window_is_frozen_and_bounded(self):
        start = 2_000_000_000_000 // BAR * BAR
        state = initialize(warmup(start), start)
        end = start + (FORWARD_BARS + 1) * BAR
        rows = {
            stamp: candle(stamp, 100, 100)
            for stamp in range(start, end, BAR)
        }
        report = advance(state, rows, end)
        self.assertEqual(report["status"], "complete")
        self.assertEqual(report["forwardEnd"], start + FORWARD_BARS * BAR)
        self.assertEqual(state["lastBarAt"], report["forwardEnd"] - BAR)
        self.assertEqual(len(state["bars"]), WARMUP + FORWARD_BARS)


if __name__ == "__main__":
    unittest.main()
