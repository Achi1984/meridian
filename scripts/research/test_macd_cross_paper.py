import copy
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import macd_cross_replay
import macd_cross_paper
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
        result = report["comparison"]["modeled"]["crossover"]
        self.assertGreater(result["longSignals"], 0)
        self.assertGreater(result["shortSignals"], 0)
        self.assertGreater(result["longTrades"], 0)
        self.assertGreater(result["shortTrades"], 0)
        self.assertTrue(all(trade["entryAt"] == trade["signalCloseAt"] + BAR for trade in result["trades"]))
        self.assertTrue(all(trade["entryAt"] < trade["exitAt"] for trade in result["trades"]))
        for trade in result["trades"]:
            self.assertAlmostEqual(
                trade["netPnl"],
                trade["grossPnl"] + trade["impactPnl"] - trade["fees"],
            )

    def test_open_exit_fee_estimate_excludes_paid_entry_fee_for_both_sides(self):
        start = 2_000_000_000_000 // BAR * BAR
        for prices, expected_side in (
                ([100, 110, 120, 130, 140, 150, 160, 170, 180], 1),
                ([100, 90, 80, 70, 60, 50, 40, 30, 20], -1)):
            with self.subTest(side=expected_side):
                state = initialize(warmup(start), start)
                rows = {}
                previous = 100
                for index, close in enumerate(prices):
                    stamp = start + index * BAR
                    rows[stamp] = candle(stamp, previous, close)
                    previous = close

                result = advance(state, rows, start + len(prices) * BAR)[
                    "comparison"
                ]["modeled"]["crossover"]
                self.assertEqual(result["openSide"], expected_side)
                open_position = result["openPosition"]
                self.assertEqual(open_position["side"], expected_side)
                expected_exit_fee = (
                    open_position["quantity"] * macd_cross_paper.DAY_FEE *
                    open_position["estimatedExitFill"]
                )
                self.assertAlmostEqual(result["estimatedOpenExitFees"], expected_exit_fee)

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
        self.assertEqual(report["comparison"]["modeled"]["crossover"]["barCount"], 0)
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
        comparison = report["comparison"]
        baseline = comparison["modeled"]["baseline"]
        self.assertEqual(baseline["barCount"], 1)
        self.assertEqual(baseline["exposure"], "long")
        self.assertGreater(baseline["fees"], 0)
        expected_baseline_exit_fees = (
            100 / (100 * (1 + macd_cross_paper.IMPACT)) *
            macd_cross_paper.DAY_FEE *
            (110 * (1 - macd_cross_paper.IMPACT))
        )
        self.assertAlmostEqual(
            baseline["estimatedOpenExitFees"], expected_baseline_exit_fees
        )
        self.assertAlmostEqual(
            baseline["fees"] - baseline["estimatedOpenExitFees"],
            100 * macd_cross_paper.DAY_FEE,
        )
        self.assertAlmostEqual(
            baseline["netPnl"],
            baseline["grossPnl"] + baseline["impactPnl"] - baseline["fees"],
        )
        self.assertFalse(report["ordersPlaced"])
        self.assertFalse(report["replayResultsIncluded"])
        self.assertEqual(
            comparison["modeled"]["basis"], "bar_open_proxy_not_observed_execution"
        )
        self.assertEqual(comparison["observed"]["basis"], "quote_observations")
        self.assertEqual(comparison["observed"]["crossover"]["fillCount"], 0)
        self.assertIsNone(comparison["observed"]["crossover"]["netPnl"])
        self.assertEqual(comparison["observed"]["crossover"]["pnlStatus"], "unavailable")
        self.assertEqual(comparison["observed"]["baseline"]["fillCount"], 0)
        self.assertIsNone(comparison["observed"]["baseline"]["netPnl"])
        self.assertEqual(comparison["observed"]["baseline"]["pnlStatus"], "unavailable")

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
        self.assertEqual(report["forwardEnd"], start + (FORWARD_BARS + 1) * BAR)
        self.assertEqual(state["lastBarAt"], report["forwardEnd"] - BAR)
        self.assertEqual(len(state["bars"]), WARMUP + FORWARD_BARS + 1)

    def test_two_run_forward_observations_do_not_catch_up_after_a_week(self):
        start = 2_000_000_000_000 // BAR * BAR
        end = start + 7 * 24 * 4 * BAR
        rows = warmup(start)
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "forward.json"
            with patch.object(
                    macd_cross_paper.time, "time",
                    side_effect=[
                        (start + 1) / 1000, (start + 1) / 1000, (end + 1) / 1000,
                    ]), \
                    patch.object(macd_cross_paper, "history", return_value=rows) as get_history:
                first = macd_cross_paper.run(path, start)
                self.assertEqual(first["status"], "collecting")
                self.assertEqual(first["comparison"]["modeled"]["crossover"]["barCount"], 0)
                self.assertEqual(first["forwardStart"], start + BAR)

                second = macd_cross_paper.run(path, end)
                self.assertEqual(second["status"], "missed_observation_window")
                self.assertFalse(second["replayResultsIncluded"])
                self.assertEqual(second["comparison"]["modeled"]["crossover"]["barCount"], 0)
                self.assertNotEqual(second["status"], "complete")
                self.assertEqual(len(load_state(path)["bars"]), WARMUP)
                get_history.assert_called_once()

    def test_historical_end_cannot_admit_a_forward_run(self):
        start = 2_000_000_000_000 // BAR * BAR
        current = start + 7 * 24 * 4 * BAR
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "forward.json"
            with patch.object(
                    macd_cross_paper.time, "time",
                    side_effect=[
                        (current + 1) / 1000, (current + 1) / 1000,
                        (current + 1) / 1000,
                    ]), \
                    patch.object(macd_cross_paper, "history", return_value=warmup(current)):
                with self.assertRaisesRegex(ValueError, "current observation boundary"):
                    macd_cross_paper.run(path, start)
                report = macd_cross_paper.run(path, current)
            self.assertEqual(report["status"], "collecting")
            self.assertEqual(report["forwardStart"], current + BAR)
            self.assertEqual(report["comparison"]["modeled"]["crossover"]["barCount"], 0)
            self.assertEqual(len(load_state(path)["bars"]), WARMUP)

    def test_run_delayed_14_minutes_persists_signal_and_models_future_open(self):
        start = 2_000_000_000_000 // BAR * BAR
        prices = [100, 110, 120, 110, 100, 90, 100, 110, 120]
        forward_rows = {}

        def candles(_symbol, _bar, first, end):
            return {
                stamp: row for stamp, row in {**warmup(start), **forward_rows}.items()
                if first <= stamp < end
            }

        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "forward.json"
            observations = []
            with patch.object(macd_cross_paper, "history", side_effect=candles), \
                    patch.object(macd_cross_paper.time, "time") as clock:
                clock.return_value = (start + 14 * 60_000) / 1000
                initial = macd_cross_paper.run(path, start)
                self.assertEqual(initial["status"], "collecting")
                self.assertEqual(initial["comparison"]["modeled"]["crossover"]["barCount"], 0)

                previous = 100
                for index, close in enumerate(prices):
                    stamp = start + index * BAR
                    forward_rows[stamp] = candle(stamp, previous, close)
                    previous = close
                    end = stamp + BAR
                    observed_at = end + 14 * 60_000
                    clock.return_value = observed_at / 1000
                    report = macd_cross_paper.run(path, end)
                    observations.append((end, observed_at, report))

            signal_report = next(
                (end, observed_at, report)
                for end, observed_at, report in observations
                if report["comparison"]["modeled"]["crossover"]["pendingSignal"]
            )
            signal_end, observed_at, report = signal_report
            pending = report["comparison"]["modeled"]["crossover"]["pendingSignal"]
            self.assertEqual(pending["observedAt"], observed_at)
            self.assertEqual(pending["signalCloseAt"], signal_end)
            self.assertEqual(pending["eligibleBarAt"], signal_end + BAR)

            persisted = load_state(path)
            recorded = next(
                item for item in persisted["signalObservations"]
                if item["signalCloseAt"] == signal_end
            )
            self.assertEqual(recorded["observedAt"], observed_at)
            self.assertEqual(recorded["eligibleBarAt"], signal_end + BAR)
            self.assertEqual(report["comparison"]["observed"]["crossover"]["fillCount"], 0)
            self.assertIsNone(report["comparison"]["observed"]["crossover"]["netPnl"])
            self.assertEqual(report["comparison"]["observed"]["baseline"]["fillCount"], 0)
            self.assertIsNone(report["comparison"]["observed"]["baseline"]["netPnl"])

            for index in range(len(prices), len(prices) + 2):
                stamp = start + index * BAR
                forward_rows[stamp] = candle(stamp, previous, previous)
                end = stamp + BAR
                clock_time = end + 14 * 60_000
                with patch.object(macd_cross_paper, "history", side_effect=candles), \
                        patch.object(macd_cross_paper.time, "time", return_value=clock_time / 1000):
                    report = macd_cross_paper.run(path, end)
                modeled_trades = report["comparison"]["modeled"]["crossover"]["trades"]
                matching = [trade for trade in modeled_trades if
                            trade["signalCloseAt"] == signal_end]
                if matching:
                    trade = matching[0]
                    self.assertEqual(trade["entryAt"], pending["eligibleBarAt"])
                    self.assertLess(trade["signalObservedAt"], trade["entryAt"])
                    self.assertEqual(trade["pnlBasis"], "modeled_bar_open")
                    break
                previous = forward_rows[stamp][4]
            else:
                self.fail("observed signal did not produce its explicitly modeled next-open outcome")

    def test_warmup_fetch_crossing_boundary_refetches_before_admission(self):
        first_end = 2_000_000_000_000 // BAR * BAR
        receipt_end = first_end + BAR
        now = {"value": first_end + BAR - 500}
        fetched_ends = []

        def candles(_symbol, _bar, first, end):
            fetched_ends.append(end)
            now["value"] = end + BAR + 500 if len(fetched_ends) == 1 else end + 1_000
            return warmup(end)

        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "forward.json"
            with patch.object(
                    macd_cross_paper.time, "time",
                    side_effect=lambda: now["value"] / 1000), \
                    patch.object(macd_cross_paper, "history", side_effect=candles):
                report = macd_cross_paper.run(path, first_end)
            state = load_state(path)

        self.assertEqual(fetched_ends, [first_end, receipt_end])
        self.assertEqual(report["status"], "collecting")
        self.assertEqual(report["forwardStart"], receipt_end + BAR)
        self.assertEqual(report["admittedAt"], receipt_end + 1_000)
        self.assertEqual(state["admissionEnd"], receipt_end)
        self.assertEqual(state["lastObservationAt"], receipt_end + 1_000)
        self.assertEqual(report["comparison"]["modeled"]["crossover"]["barCount"], 0)

    def test_signal_fetch_crossing_boundary_defers_and_persists_eligibility(self):
        end = 2_000_000_000_000 // BAR * BAR
        admission_end = end - BAR
        state = initialize(
            {stamp: candle(stamp, 100, 100)
             for stamp in range(admission_end - WARMUP * BAR, admission_end, BAR)},
            admission_end,
            admission_end + 1_000,
        )
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "forward.json"
            save_state(path, state)
            now = {"value": end + BAR - 500}

            def signal_candles(_symbol, _bar, first, stop):
                now["value"] = end + BAR + 500
                return {
                    end - BAR: candle(end - BAR, 100, 90)
                } if first <= end - BAR < stop else {}

            with patch.object(
                    macd_cross_paper.time, "time",
                    side_effect=lambda: now["value"] / 1000), \
                    patch.object(macd_cross_paper, "history", side_effect=signal_candles):
                report = macd_cross_paper.run(path, end)

            pending = report["comparison"]["modeled"]["crossover"]["pendingSignal"]
            self.assertEqual(pending["signalCloseAt"], end)
            self.assertEqual(pending["observedAt"], end + BAR + 500)
            self.assertEqual(pending["eligibleBarAt"], end + 2 * BAR)
            self.assertGreater(pending["eligibleBarAt"], pending["observedAt"])
            self.assertEqual(report["comparison"]["observed"]["crossover"]["fillCount"], 0)
            self.assertIsNone(report["comparison"]["observed"]["crossover"]["netPnl"])

            saved = load_state(path)
            self.assertEqual(saved["signalObservations"][0], pending)
            next_end = end + BAR
            now["value"] = next_end + 1_000

            def next_candles(_symbol, _bar, first, stop):
                return {
                    next_end - BAR: candle(next_end - BAR, 90, 80)
                } if first <= next_end - BAR < stop else {}

            with patch.object(
                    macd_cross_paper.time, "time",
                    side_effect=lambda: now["value"] / 1000), \
                    patch.object(macd_cross_paper, "history", side_effect=next_candles):
                restarted = macd_cross_paper.run(path, next_end)
            reloaded = load_state(path)
            persisted_pending = next(
                item for item in reloaded["signalObservations"]
                if item["signalCloseAt"] == end
            )
            self.assertEqual(persisted_pending, pending)
            self.assertEqual(
                restarted["comparison"]["modeled"]["crossover"]["pendingSignal"],
                pending,
            )
            self.assertEqual(restarted["comparison"]["modeled"]["crossover"]["tradeCount"], 0)

    def test_completed_run_readback_returns_immutable_terminal_report(self):
        start = 2_000_000_000_000 // BAR * BAR
        data = warmup(start)
        for index in range(FORWARD_BARS + 1):
            stamp = start + index * BAR
            price = 100 * 1.001 ** index if index < FORWARD_BARS - 2 else 1.0
            data[stamp] = candle(stamp, price, price)

        def candles(_symbol, _bar, first, end):
            return {stamp: row for stamp, row in data.items() if first <= stamp < end}

        terminal_end = start + (FORWARD_BARS + 1) * BAR
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "forward.json"
            with patch.object(macd_cross_paper, "history", side_effect=candles), \
                    patch.object(macd_cross_paper.time, "time") as clock:
                for step in range(FORWARD_BARS + 2):
                    end = start + step * BAR
                    clock.return_value = (end + 1_000) / 1000
                    report = macd_cross_paper.run(path, end)
                self.assertEqual(end, terminal_end)
                self.assertEqual(report["status"], "complete")

                persisted_before = path.read_bytes()
                terminal_before = load_state(path)["terminalReport"]
                readback = macd_cross_paper.run(path, terminal_end)
                persisted_after = path.read_bytes()
                terminal_after = load_state(path)["terminalReport"]

        self.assertEqual(readback, report)
        self.assertEqual(terminal_after, terminal_before)
        self.assertEqual(persisted_after, persisted_before)
        self.assertEqual(
            readback["comparison"]["modeled"]["crossover"]["tradeCount"],
            report["comparison"]["modeled"]["crossover"]["tradeCount"],
        )
        self.assertEqual(
            readback["comparison"]["modeled"]["crossover"]["netPnl"],
            report["comparison"]["modeled"]["crossover"]["netPnl"],
        )

    def test_missed_window_terminal_render_does_not_discover_unobserved_signal(self):
        start = 2_000_000_000_000 // BAR * BAR
        data = warmup(start)
        for index in range(674):
            price = 100 * 1.001 ** index if index < 670 else 1.0
            stamp = start + index * BAR
            data[stamp] = candle(stamp, price, price)

        late_end = start + 671 * BAR
        gap_end = start + 674 * BAR
        clock = {"value": start + 1_000}

        def candles(_symbol, _bar, first, end):
            if end == late_end:
                clock["value"] = end + BAR + 500
            return {stamp: row for stamp, row in data.items() if first <= stamp < end}

        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "forward.json"
            with patch.object(
                    macd_cross_paper.time, "time",
                    side_effect=lambda: clock["value"] / 1000), \
                    patch.object(macd_cross_paper, "history", side_effect=candles):
                for index in range(672):
                    end = start + index * BAR
                    clock["value"] = end + 1_000
                    before_gap = macd_cross_paper.run(path, end)

                before_state = load_state(path)
                before = before_gap["comparison"]["modeled"]["crossover"]
                clock["value"] = gap_end + 1_000
                missed = macd_cross_paper.run(path, gap_end)
                after = missed["comparison"]["modeled"]["crossover"]
                state_after_gap = load_state(path)
                readback = macd_cross_paper.run(path, gap_end)
                state_after_readback = load_state(path)

        self.assertEqual(before_gap["lastObservationAt"], late_end + BAR + 500)
        self.assertEqual(before["signalCount"], 2)
        self.assertIsNone(before["pendingSignal"])
        self.assertEqual(missed["status"], "missed_observation_window")
        self.assertEqual(after["signalCount"], before["signalCount"])
        self.assertEqual(after["longSignals"], before["longSignals"])
        self.assertEqual(after["shortSignals"], before["shortSignals"])
        self.assertEqual(after["pendingSignal"], before["pendingSignal"])
        self.assertEqual(after["trades"], before["trades"])
        self.assertEqual(after["tradeCount"], before["tradeCount"])
        self.assertEqual(after["netPnl"], before["netPnl"])
        self.assertEqual(state_after_gap["signalObservations"], before_state["signalObservations"])
        self.assertEqual(state_after_gap["lastObservationAt"], before_state["lastObservationAt"])
        self.assertEqual(readback, missed)
        self.assertEqual(
            state_after_readback["terminalReport"],
            state_after_gap["terminalReport"],
        )


if __name__ == "__main__":
    unittest.main()
