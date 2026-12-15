import unittest
from unittest.mock import patch

import btc_grid_paper as grid
import btc_grid_window as study


def historical_rows(now, *, changed_outside_window=False):
    first = grid.START - 7 * 86400000
    result = []
    for index, timestamp in enumerate(range(first, now // grid.BAR * grid.BAR, grid.BAR)):
        close = 100 + index % 20 / 10
        if changed_outside_window and not study.TRAIN_START <= timestamp < study.END:
            close = 200 + index % 20 / 10
        result.append([
            str(timestamp), str(close), str(close + 1), str(close - 1), str(close),
            "1", "1", "1", "1",
        ])
    return list(reversed(result))


class GridReportTests(unittest.TestCase):
    def report(self, now, *, changed_outside_window=False):
        source = historical_rows(now, changed_outside_window=changed_outside_window)
        with patch.object(grid, "december_window", wraps=grid.december_window) as window, \
                patch.object(grid, "read", return_value=source) as read:
            report = grid.build_report(now)
        read.assert_called_once_with(
            "market/history-candles", instId="BTC-USDT", bar="15m", after=now, limit=100,
        )
        return report, source, window.call_args.args[1]

    def test_archive_keeps_inventory_marks_and_sells_but_suppresses_bids(self):
        warmup = [(100, 103, 97, 100)]*672
        old = [(100, 103, 97, 100)]*3
        cutoff = grid.START + len(old)*grid.BAR
        prior = grid.simulate(warmup+old, include_accounts=True)
        boundary = grid.simulate(warmup+old, include_accounts=True, archive_at=cutoff)
        audit = boundary.pop("archiveFills")
        self.assertEqual(boundary, prior)
        self.assertEqual(audit["lastBarBeforeCutoff"]["fixed"], {"buyFills": 1, "sellFills": 1})
        self.assertEqual(audit["sinceCutoff"]["fixed"], {"buyFills": 0, "sellFills": 0})
        # New bars first cross only bids, then only asks.
        prices = [(100, 100, 90, 99), (99, 110, 99, 105)]
        after_bid = grid.simulate(warmup+old+prices[:1], include_accounts=True, archive_at=cutoff)
        after_ask = grid.simulate(warmup+old+prices, include_accounts=True, archive_at=cutoff)
        for arm, before in prior["accountStates"].items():
            fills = after_ask["archiveFills"]["sinceCutoff"][arm]
            self.assertEqual(fills["buyFills"], 0)
            self.assertEqual(fills["sellFills"], after_ask["accounts"][arm]["fills"] - before["fills"])
            after = after_bid["accountStates"][arm]
            self.assertEqual((after["btc"], after["cash"]), (before["btc"], before["cash"]))
            self.assertAlmostEqual(after["equity"], after["cash"]+99*after["btc"])
            self.assertLessEqual(after_ask["accountStates"][arm]["btc"], before["btc"])
        self.assertLess(after_ask["accountStates"]["fixed"]["btc"], prior["accountStates"]["fixed"]["btc"])

    def test_archive_does_not_endow_future_grid_cohorts(self):
        from btc_grid_decline import DISCOVERY, DAY, cohort, report
        missing = report([], DISCOVERY+DAY, archive_at=DISCOVERY+grid.BAR, prior={})
        self.assertEqual(missing["retrospective"]["status"], "archived")
        self.assertNotIn("arms", missing["retrospective"])
        self.assertEqual(cohort([], DISCOVERY+DAY, DISCOVERY, DISCOVERY+DAY,
                                archive_at=DISCOVERY)["status"], "archived")
        self.assertEqual(grid.december_window(study.END, [], archive_at=study.START)["phase"], "archived")

    def test_scheduled_and_waiting_have_no_pnl(self):
        scheduled, _, _ = self.report(study.START - grid.BAR)
        window = scheduled["decemberWindow"]
        self.assertEqual(window["phase"], "scheduled")
        self.assertEqual(window["barsCovered"], 0)
        self.assertEqual(window["barsExpected"], 672)
        self.assertNotIn("arms", window)
        self.assertNotIn("markPrice", window)

        waiting, _, _ = self.report(study.START + grid.BAR - 1)
        window = waiting["decemberWindow"]
        self.assertEqual(window["phase"], "waiting")
        self.assertEqual(window["barsCovered"], 0)
        self.assertNotIn("arms", window)
        self.assertNotIn("markPrice", window)

    def test_first_closed_bar_and_legacy_fields(self):
        now = study.START + grid.BAR
        report, source, source_rows = self.report(now)
        window = report["decemberWindow"]
        self.assertEqual(window["phase"], "collecting")
        self.assertTrue(window["provisional"])
        self.assertEqual(window["barsCovered"], 1)
        self.assertEqual(window["barsExpected"], 672)
        self.assertEqual(window["valuationAt"], now)
        source_row = next(row for row in source_rows if row["timestamp"] == study.START)
        raw_row = next(row for row in source if int(row[0]) == study.START)
        self.assertEqual(source_row, {
            "timestamp": int(raw_row[0]), "open": float(raw_row[1]), "high": float(raw_row[2]),
            "low": float(raw_row[3]), "close": float(raw_row[4]), "closed": raw_row[-1] == "1",
        })
        for arm in window["arms"].values():
            self.assertIn("markToMarket", arm)
            self.assertIn("hypotheticalLiquidation", arm)

        bars = [tuple(map(float, row[1:5])) for row in reversed(source)]
        legacy = grid.simulate(bars)
        self.assertEqual({key: report[key] for key in legacy}, legacy)
        self.assertEqual(set(report), set(legacy) | {"asOf", "lastClose", "phase", "decemberWindow", "modelPauseComparison", "fixedGridBuyPause"})
        self.assertEqual(report["phase"], "running")
        self.assertEqual(report["modelPauseComparison"]["pausedBars"], legacy["decisions"]["pause"])
        self.assertNotIn("modelPauseComparison", window)

    def test_gate_counts_partition_bars_including_unfilled_quotes(self):
        wide = (100., 103., 97., 100.)
        narrow = (100., 100., 100., 100.)
        # A sentinel on the previous bar causes a quote-free decision.
        sentinel = (100., 999., 97., 100.)
        for spread, training, reason, filled in (
            (1., [wide]*672, "full", 1),
            (.12, [wide]*672, "half", 1),
            (0., [wide]*672, "nonpositiveScore", 0),
            (1., [narrow]*671 + [wide], "insufficientNeighbors", 0),
        ):
            def quotes(window, account, fixed, anchor):
                if window[-1][1] == 999.:
                    return []
                return [(1, 100.-spread, 25.), (-1, 100.+spread, 25.)]

            with self.subTest(reason=reason), patch.object(grid, "quotes", quotes):
                report = grid.simulate(training + [sentinel, wide, narrow])
                gates = report["modelGateBars"]
                expected = dict(noAdaptiveQuote=1, insufficientNeighbors=0, nonpositiveScore=0,
                                full=0, half=0, permittedWithFill=filled, permittedWithoutFill=filled)
                expected[reason] = 2
                self.assertEqual(gates, expected)
                self.assertEqual(report["accounts"]["model"]["fills"], 2 * filled)
                self.assertEqual(report["decisions"]["pause"],
                                 gates["insufficientNeighbors"] + gates["nonpositiveScore"])

    def test_independent_paused_quotes_use_same_mark_and_fees(self):
        # Warmup supplies no penetrations. The model pauses on all three quotes.
        # Full-size buy and sell target different bars, then neither is touched.
        training = [(100, 100, 100, 100)] * 672
        future = [(100, 100, 98, 100), (100, 103, 100, 103), (103, 103, 103, 103)]
        def quotes(window, account, fixed, anchor):
            close = window[-1][3]
            return [(1, close-1, 25), (-1, close+1, 25)]
        with patch.object(grid, "quotes", quotes):
            base = grid.simulate(training + future, include_accounts=True)
            result = grid.simulate(training + future, include_accounts=True, compare_pauses=True)
        comparison = result.pop("modelPauseComparison")
        self.assertEqual(base, result)
        self.assertEqual(comparison["pausedBars"], 3)
        self.assertEqual(comparison["hypotheticalFillBars"], 2)
        self.assertEqual([comparison[k] for k in ("positiveBars", "negativeBars", "tiedBars")], [1, 1, 1])
        self.assertAlmostEqual(comparison["sumExcessUSDT"], 25/99 - 2*25/101 - 2*25*grid.FEE)

    def test_paired_quotes_respect_starting_inventory_and_reset_each_bar(self):
        account = dict(cash=0, btc=.01, fills=7, fees=1.5)
        before = account.copy()
        summary = dict(pausedBars=0, hypotheticalFillBars=0, positiveBars=0, negativeBars=0,
                       tiedBars=0, sumExcessUSDT=0.)
        # Only the existing small BTC inventory can sell; no cash can fund the bid.
        for _ in range(2):
            grid.compare_paused_quote(summary, account, [(1, 99, 25), (-1, 101, 25)], (100, 105, 95, 100))
        self.assertEqual(account, before)
        self.assertEqual(summary["positiveBars"], 2)
        self.assertEqual(summary["hypotheticalFillBars"], 2)
        self.assertAlmostEqual(summary["sumExcessUSDT"], 2*(.01-.01*101*grid.FEE))

    def test_full_and_post_end_reports_freeze_causally(self):
        final, _, _ = self.report(study.END)
        window = final["decemberWindow"]
        self.assertEqual(window["phase"], "final")
        self.assertFalse(window["provisional"])
        self.assertEqual(window["barsCovered"], 672)
        self.assertEqual(window["valuationAt"], study.END)

        later, _, _ = self.report(study.END + 2 * grid.BAR)
        changed, _, _ = self.report(study.END + 2 * grid.BAR, changed_outside_window=True)
        self.assertEqual(later["decemberWindow"], window)
        self.assertEqual(changed["decemberWindow"], window)


if __name__ == "__main__":
    unittest.main()
