"""Offline regression tests for the paper tracker's signal vs fill reporting."""
import datetime as dt
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import forward_tracker as tracker


def bar(day, price=100):
    stamp = dt.datetime.combine(day, dt.time.min, dt.timezone.utc)
    return int(stamp.timestamp() * 1000), price, price + 2, price - 2, price, 0


class PendingExitTest(unittest.TestCase):
    def report(self, bars, expected):
        now = dt.datetime.combine(expected + dt.timedelta(1), dt.time.min, dt.timezone.utc)
        with tempfile.TemporaryDirectory() as temp, patch.object(tracker, "COINS", ["SOL"]), \
                patch.object(tracker, "load_bars", return_value=bars) as load, \
                patch.object(tracker, "load_oi", return_value={}), patch("builtins.print"):
            out = Path(temp) / "report.json"
            summary = Path(temp) / "summary.md"
            with patch.object(tracker, "open", side_effect=lambda path, mode:
                              open(summary if path == "summary.md" else path, mode)):
                tracker.main(out, now)
            load.assert_called_once_with("SOLUSDT", expected)
            result = json.loads(out.read_text())
            self.assertEqual(result["expectedBarDay"], expected.isoformat())
            self.cluster = result["d2ClusterPaper"]
            return result["variants"]["D2"]["coins"]["SOL"], summary.read_text()

    def test_short_and_long_exit_only_booked_at_next_open(self):
        day = tracker.FORWARD_START
        warmup = [bar(d) for d in tracker.days_through(tracker.WARMUP_FROM, day - dt.timedelta(2))]
        for move, side in [(-1, "short"), (1, "long")]:
            bars = warmup + [bar(day - dt.timedelta(1), 100 + move), bar(day, 100 + move),
                             bar(day + dt.timedelta(1), 100 - move)]
            row, summary = self.report(bars, day + dt.timedelta(1))
            self.assertEqual(self.cluster["cappedActive"], ["SOL"])
            self.assertEqual(row["barStatus"], "current")
            self.assertEqual(row["open"]["side"], side)
            self.assertEqual(row["pendingExit"], {"signalDay": "2026-12-17", "expectedOpenDay": "2026-12-18"})
            self.assertIn("Ausstieg zum Open 2026-12-18 ausstehend", summary)
            self.assertEqual(row["closedTrades"], 0)
            filled, summary = self.report(bars + [bar(day + dt.timedelta(2), 100)], day + dt.timedelta(2))
            self.assertEqual(self.cluster["cappedActive"], [])
            self.assertEqual(len(self.cluster["grants"]), 1)
            self.assertIsNone(filled["open"])
            self.assertIsNone(filled["pendingExit"])
            self.assertEqual(filled["closedTrades"], 1)
            self.assertNotIn("ausstehend", summary)

    def test_distinguishes_missing_stale_and_internal_gap(self):
        first = tracker.WARMUP_FROM
        last = first + dt.timedelta(2)
        for bars, status, count in [([], "missing", 3), ([bar(first)], "stale", 2),
                                    ([bar(first), bar(last)], "gap", 1)]:
            row, summary = self.report(bars, last)
            self.assertEqual(self.cluster["status"], "incomplete")
            self.assertEqual(row["barStatus"], status)
            self.assertEqual(row["missingBarDays"], count)
            self.assertIsNone(row["pendingExit"])
            self.assertIn("vorläufig", summary)


if __name__ == "__main__":
    unittest.main()
