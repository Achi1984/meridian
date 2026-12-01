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
        self.assertEqual(set(report), set(legacy) | {"asOf", "lastClose", "phase", "decemberWindow"})
        self.assertEqual(report["phase"], "running")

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
