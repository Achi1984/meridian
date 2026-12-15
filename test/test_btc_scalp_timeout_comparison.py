import importlib.util
import json
import pathlib
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "compare_btc_scalp_timeouts",
    ROOT / "scripts/research/compare_btc_scalp_timeouts.py",
)
REPORT = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(REPORT)


class BtcScalpTimeoutComparisonTests(unittest.TestCase):
    def setUp(self):
        self.window = ("2026-12-01T05:23:04Z", "2026-12-01T07:16:40Z")

    def test_snapshot_pairs_only_identical_closed_entries(self):
        with (ROOT / "test/fixtures/btc-scalp-timeout-comparison-snapshot.json").open() as source:
            report = json.load(source)
        result = REPORT.compare_report(report, *self.window)

        self.assertEqual(result["paired_count"], 2)
        self.assertAlmostEqual(result["paired_net_usdt"]["10"], -0.9110324, places=7)
        self.assertAlmostEqual(result["paired_net_usdt"]["20"], -0.8183028, places=7)
        self.assertAlmostEqual(result["difference_20_minus_10_usdt"], 0.0927296, places=7)
        self.assertEqual(result["unmatched_closed"], {"10": 1, "20": 0})
        self.assertEqual(result["incomplete"], {"10": 1, "20": 1})
        self.assertEqual(result["basis"], "Modeled net PnL after fees and impact, before funding")

    def test_entry_and_exit_must_both_be_inside_inclusive_window(self):
        trade = {
            "at": 1000,
            "entry": 10,
            "side": 1,
            "exitBar": 2000,
            "exit": 11,
            "reason": "timeout",
            "pnl": 1,
        }
        report = {"timeoutComparison": {"arms": {
            "10": {"closed": 1, "trades": [trade]},
            "20": {"closed": 1, "trades": [dict(trade)]},
        }}}

        for bounds, expected_pairs in [
            (("1970-01-01T00:00:01Z", "1970-01-01T00:01:01.999Z"), 0),
            (("1970-01-01T00:00:01Z", "1970-01-01T00:01:02Z"), 1),
            (("1970-01-01T00:00:01.001Z", "1970-01-01T00:01:02Z"), 0),
        ]:
            with self.subTest(bounds=bounds):
                result = REPORT.compare_report(report, *bounds)
                self.assertEqual(result["paired_count"], expected_pairs)
                self.assertEqual(
                    result["evidence"],
                    "paired" if expected_pairs else "insufficient_evidence",
                )

    def test_exit_bar_must_be_complete_before_the_window_end(self):
        trade = {
            "at": 60000,
            "entry": 10,
            "side": 1,
            "exitBar": 120000,
            "exit": 11,
            "reason": "timeout",
            "pnl": 1,
        }
        report = {"timeoutComparison": {"arms": {
            "10": {"closed": 1, "trades": [trade]},
            "20": {"closed": 1, "trades": [dict(trade)]},
        }}}

        for end, expected_pairs in [
            ("1970-01-01T00:02:00Z", 0),
            ("1970-01-01T00:02:59.999Z", 0),
            ("1970-01-01T00:03:00Z", 1),
        ]:
            with self.subTest(end=end):
                result = REPORT.compare_report(
                    report, "1970-01-01T00:01:00Z", end
                )
                self.assertEqual(result["paired_count"], expected_pairs)
                self.assertEqual(
                    result["incomplete"],
                    {"10": int(not expected_pairs), "20": int(not expected_pairs)},
                )

    def test_precise_exit_timestamp_can_be_used_without_waiting_for_bar_close(self):
        trade = {
            "at": 60000,
            "entry": 10,
            "side": 1,
            "exitBar": 120000,
            "exitAt": 121000,
            "exit": 11,
            "reason": "stop",
            "pnl": 1,
        }
        report = {"timeoutComparison": {"arms": {
            "10": {"closed": 1, "trades": [trade]},
            "20": {"closed": 1, "trades": [dict(trade)]},
        }}}

        result = REPORT.compare_report(
            report, "1970-01-01T00:01:00Z", "1970-01-01T00:02:01Z"
        )

        self.assertEqual(result["paired_count"], 1)

    def test_ambiguous_duplicate_entry_is_excluded_from_all_pair_counts(self):
        trade = {
            "at": 1000,
            "entry": 10,
            "side": 1,
            "exitBar": 2000,
            "exit": 11,
            "reason": "timeout",
            "pnl": 1,
        }
        report = {"timeoutComparison": {"arms": {
            "10": {"closed": 2, "trades": [trade, dict(trade)]},
            "20": {"closed": 1, "trades": [dict(trade)]},
        }}}

        result = REPORT.compare_report(
            report, "1970-01-01T00:00:01Z", "1970-01-01T00:01:02Z"
        )

        self.assertEqual(result["paired_count"], 0)
        self.assertEqual(result["paired_net_usdt"], {"10": None, "20": None})
        self.assertEqual(result["difference_20_minus_10_usdt"], None)
        self.assertEqual(result["ambiguous"], {"10": 2, "20": 1})
        self.assertEqual(result["unmatched_closed"], {"10": 0, "20": 0})
        self.assertEqual(result["evidence"], "insufficient_evidence")

    def test_incomplete_closed_and_open_rows_are_identified(self):
        open_position = {"at": 1500, "entry": 10, "side": 1}
        report = {"timeoutComparison": {"arms": {
            "10": {"closed": 1, "trades": [{"at": 1500, "entry": 10}], "position": open_position},
            "20": {"closed": 0, "trades": []},
        }}}

        result = REPORT.compare_report(
            report, "1970-01-01T00:00:01Z", "1970-01-01T00:00:02Z"
        )

        self.assertEqual(result["incomplete"], {"10": 2, "20": 0})
        self.assertEqual(result["evidence"], "insufficient_evidence")

    def test_truncated_journal_is_ambiguous_only_for_windows_before_retained_history(self):
        retained = [
            {
                "at": at,
                "entry": 10,
                "side": 1,
                "exitBar": at + 60000,
                "exit": 11,
                "reason": "stop",
                "pnl": 1,
            }
            for at in (120000, 240000)
        ]
        report = {"timeoutComparison": {"arms": {
            "10": {"closed": 3, "trades": retained},
            "20": {"closed": 2, "trades": [dict(row) for row in retained]},
        }}}

        older = REPORT.compare_report(
            report, "1970-01-01T00:01:00Z", "1970-01-01T00:06:00Z"
        )
        recent = REPORT.compare_report(
            report, "1970-01-01T00:02:00Z", "1970-01-01T00:06:00Z"
        )

        self.assertEqual(older["coverage"]["status"], "ambiguous_truncated_journal")
        self.assertEqual(older["coverage"]["arms"]["10"]["truncated_closed_count"], 1)
        self.assertEqual(older["evidence"], "ambiguous_coverage")
        self.assertEqual(recent["coverage"]["status"], "complete")
        self.assertEqual(recent["evidence"], "paired")


    def test_paired_costs_use_fixed_quantity_for_long_short_timeouts_and_gap_stops(self):
        def modeled(at, side, raw_exit, reason):
            entry = 100 * (1 + side * .0005)
            adjusted_exit = raw_exit * (1 - side * .0005)
            quantity = 100 / entry
            pnl = quantity * (side * (adjusted_exit - entry) - .0008 * (entry + adjusted_exit))
            return dict(at=at, side=side, entry=entry, exit=adjusted_exit, pnl=pnl,
                        reason=reason, exitBar=at+9*60000)

        arms = {}
        # A long gaps below its stop; the short exits at a different timeout in each arm.
        for duration, short_exit in [("10", 98), ("20", 97)]:
            gap = modeled(0, 1, 96, "stop")
            timeout = modeled(1200000, -1, short_exit, "timeout")
            timeout["exitBar"] = timeout["at"] + (int(duration)-1)*60000
            arms[duration] = dict(closed=2, trades=[gap, timeout])
        report = {"timeoutComparison": {"arms": arms}}
        bounds = ("1970-01-01T00:00:00Z", "1970-01-01T01:00:00Z")
        result = REPORT.compare_report(report, *bounds)
        for duration, short_exit in [("10", 98), ("20", 97)]:
            arm = result["cost_attribution"][duration]
            totals = arm["usdt"]
            self.assertEqual(arm["matched_model_count"], 2)
            long_qty, short_qty = 100 / 100.05, 100 / 99.95
            self.assertAlmostEqual(totals["gross_move"], -4*long_qty + (100-short_exit)*short_qty)
            self.assertAlmostEqual(totals["fees"], .0008 * (
                long_qty * (100.05 + 96*.9995) + short_qty * (99.95 + short_exit*1.0005)))
            self.assertAlmostEqual(totals["impact_cost"], .0005 * (
                long_qty*(100+96) + short_qty*(100+short_exit)))
            self.assertAlmostEqual(totals["gross_move"]-totals["impact_cost"]-totals["fees"],
                                   result["paired_net_usdt"][duration])
            self.assertEqual(totals["net"], result["paired_net_usdt"][duration])

        arms["10"]["trades"][0]["pnl"] += 1
        arms["20"]["trades"][1]["reason"] = "unknown_model"
        partial = REPORT.compare_report(report, *bounds)
        self.assertEqual(partial["paired_count"], 2)
        self.assertEqual(partial["cost_attribution"]["10"]["mismatch_count"], 1)
        self.assertEqual(partial["cost_attribution"]["20"]["unsupported_count"], 1)
        for arm in partial["cost_attribution"].values():
            self.assertEqual(arm["matched_model_count"], 1)
            self.assertIsNone(arm["usdt"])
        arms["20"]["trades"] = []
        empty = REPORT.compare_report(report, *bounds)
        self.assertEqual(empty["paired_count"], 0)
        self.assertTrue(all(arm["usdt"] is None for arm in empty["cost_attribution"].values()))

    def test_non_utc_window_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "must use UTC"):
            REPORT.compare_report(
                {"timeoutComparison": {"arms": {"10": {"trades": []}, "20": {"trades": []}}}},
                "2026-12-01T05:23:04+01:00",
                "2026-12-01T07:16:40Z",
            )


if __name__ == "__main__":
    unittest.main()
