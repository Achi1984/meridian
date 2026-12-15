import copy
import unittest
from unittest.mock import Mock

from test_top100_runner_paper import T, feed
from top100_runner_retry import WINDOW_MS, retry_report, update_retry


class RetryTest(unittest.TestCase):
    def setUp(self):
        self.state = dict(cashUSDT="1000", positions={}, closed=[], decisions={}, feeBpsPerSide="20")
        self.add("legacy", "TimeoutError", T-1)
        self.add("technical", "URLError")
        self.add("illiquid", "insufficient_bid_depth")
        self.add("too_costly", "round_trip_cost_above_one_percent")
        self.step(T, Mock(side_effect=AssertionError))
        self.study = self.state["quoteRetryShadow"]
        self.row = self.study["signals"]["technical"]

    def add(self, ident, reason, at=T):
        self.state["decisions"][ident] = dict(asset="algorand", symbol="ALGO-USDT", status="skipped",
                                              detectedAt=at, checkedAt=at+1, reason=reason)

    def step(self, now, fetch):
        from top100_runner_paper import observe_exits
        update_retry(self.state, now, fetch, lambda: now, observe_exits)

    def test_recovered_quote_and_real_exit_are_shadow_only(self):
        baseline = copy.deepcopy({k:v for k,v in self.state.items() if k != "quoteRetryShadow"})
        self.assertEqual(list(self.study["signals"]), ["technical"])
        at = T + 60_000
        self.step(at, feed(at))
        self.assertEqual(self.row["status"], "open")
        self.assertEqual(self.row["retryQuote"]["bookTimeMs"], at)
        self.step(at+60_000, feed(at+60_000, bid="0.93"))
        self.assertEqual(self.row["closed"]["reason"], "stop")
        self.assertTrue(self.row["closed"]["netPnlUSDT"].startswith("-"))
        self.assertEqual(baseline, {k:v for k,v in self.state.items() if k != "quoteRetryShadow"})
        self.step(at+120_000, Mock(side_effect=AssertionError))
        report, = retry_report(self.study)["signals"]
        self.assertEqual((report["status"], report["retryAttemptAt"], report["exitAt"]),
                         ("closed", at, at+60_000))

    def test_failed_probe_consumes_only_attempt(self):
        request = Mock(side_effect=TimeoutError())
        self.step(T+10_000, request)
        self.step(T+20_000, request)
        self.assertEqual(request.call_count, 1)
        self.assertEqual((self.row["status"], self.row["reason"]), ("retry_failed", "TimeoutError"))

    def test_overdue_never_queried(self):
        self.step(T+WINDOW_MS+1, Mock(side_effect=AssertionError))
        self.assertEqual(self.row["status"], "expired")
        self.assertNotIn("retryAttemptAt", self.row)

    def test_late_response_not_counted_as_entry(self):
        at = T+WINDOW_MS
        from top100_runner_paper import observe_exits
        times = iter((at, at+1, at+2))
        update_retry(self.state, at, feed(at), lambda: next(times), observe_exits)
        self.assertEqual(self.row["reason"], "outside_entry_window")
        self.assertNotIn("position", self.row)

    def test_changed_capacity_and_stale_book(self):
        self.state["cashUSDT"] = "99"
        self.step(T+60_000, Mock(side_effect=AssertionError))
        self.assertEqual(self.row["status"], "ineligible_at_retry")
        self.add("second", "TimeoutError", T+60_000)
        self.state["cashUSDT"] = "1000"
        self.step(T+60_001, Mock(side_effect=AssertionError))
        self.step(T+60_200, feed(T+60_001))
        self.assertEqual(self.study["signals"]["second"]["reason"], "book_not_newer_than_failed_attempt")
