import copy
import io
import json
import unittest
from unittest.mock import patch

import short_radar as radar
import short_radar_comparison as study


START = study.PROTOCOL["start"]
BAR = study.BAR


class ComparisonTest(unittest.TestCase):
    def setUp(self):
        self.now = START-1
        self.state = study.register(None, self.now)
        self.state["publishedAt"] = START-1000
        self.rows = []
        self.fail_quote = False

    def alert(self, symbol="A", detected=None, close=None):
        detected = self.now if detected is None else detected
        return dict(instrument=symbol, closedAt=detected-BAR if close is None else close,
                    detectedAt=detected, brokenLow=100)

    def book(self, symbol, minimum):
        if self.fail_quote:
            raise ValueError("unavailable")
        return dict(at=self.now, observedAt=self.now, bid=99, ask=99.1)

    def read(self, *args, **kwargs):
        return self.rows

    def advance(self, alerts=(), errors=None, end=None):
        self.state = study.observe(self.state, alerts, end or self.now//BAR*BAR,
                                   errors or {}, self.book, self.read, lambda: self.now)
        return self.state

    def test_registration_and_protocol_are_fail_closed(self):
        self.assertEqual(study.register(None, START)["status"], "unregistered")
        self.assertEqual(study.register(None, START+BAR)["status"], "unregistered")
        changed = copy.deepcopy(self.state)
        changed["protocol"]["holdMs"] += 1
        with self.assertRaises(ValueError):
            study.register(changed, START)
        no_proof = copy.deepcopy(self.state)
        del no_proof["publishedAt"]
        with self.assertRaises(ValueError):
            study.observe(no_proof, [], START, {}, self.book, self.read, lambda: START)
        proved = study.observe(no_proof, [], START, {}, self.book, self.read,
                               lambda: START, START-1000)
        self.assertEqual(proved["publishedAt"], START-1000)
        with self.assertRaises(ValueError):
            study.observe(no_proof, [], START, {}, self.book, self.read,
                          lambda: START, START)
        changed = copy.deepcopy(self.state)
        changed["registeredAt"] = START
        with self.assertRaises(ValueError):
            study.register(changed, START)

    def test_retest_no_lookahead_and_no_pre_detection_bar(self):
        self.now = START+1000
        self.advance([self.alert()])
        event = self.state["events"][0]
        self.rows = [[str(START), "99", "101", "98", "99", "0", "1"],
                     [str(START+BAR), "99", "101", "98", "99", "0", "1"]]
        self.now = START+BAR+1000
        self.advance()
        self.assertNotIn("signalAt", self.state["events"][0]["retest"])
        self.now = START+2*BAR+1000
        self.advance()
        retest = self.state["events"][0]["retest"]
        self.assertEqual(retest["signalAt"], START+2*BAR)
        self.assertEqual(retest["entryAt"], self.now)
        self.assertEqual(event["immediate"]["entryAt"], START+1000)

    def test_retry_restart_duplicate_and_bounded_exit(self):
        self.now = START+1000
        alert = self.alert(close=START-3*BAR)
        self.fail_quote = True
        self.advance([alert])
        self.assertTrue(self.state["events"][0]["immediate"]["quoteUnavailable"])
        self.state = json.loads(json.dumps(self.state))
        self.now += 1000
        self.fail_quote = False
        self.advance([alert])
        event = self.state["events"][0]
        self.assertTrue(event["backfilled"])
        self.assertEqual(len(self.state["events"]), 1)
        self.assertEqual(event["immediate"]["status"], "open")
        self.now += BAR
        self.advance()
        arm = self.state["events"][0]["immediate"]
        self.assertEqual(arm["status"], "closed")
        self.assertEqual(arm["exitReason"], "hold")
        self.assertIn("between quotes unknown", arm["stopCoverage"])
        self.assertGreater(arm["feesUSDT"], 0)
        self.assertGreater(arm["impactUSDT"], 0)
        self.assertEqual(self.state["summary"]["immediate"]["account"]["funding"], "unknown")

    def test_immediate_entry_retries_fresh_quote_in_same_observation(self):
        self.now = START+1000
        calls = []
        def book(symbol, minimum):
            calls.append((minimum, self.now))
            if len(calls) == 1:
                raise OSError("transient")
            return dict(at=self.now, observedAt=self.now, bid=99, ask=99.1)
        def sleep(seconds):
            self.now += int(seconds*1000)
        self.state = study.observe(self.state, [self.alert()], START, {}, book, self.read,
                                   lambda: self.now, sleeper=sleep)
        arm = self.state["events"][0]["immediate"]
        self.assertEqual(arm["status"], "open")
        self.assertEqual(arm["quoteAttempts"], 2)
        self.assertTrue(arm["quoteUnavailable"])
        self.assertEqual(arm["entryAt"], START+1250)
        self.assertGreater(calls[1][0], calls[0][0])

    def test_entry_retry_never_accepts_after_deadline(self):
        self.now = START+1000
        calls = []
        def book(symbol, minimum):
            calls.append(minimum)
            self.now += study.PROTOCOL["entryWindowMs"]+1
            raise OSError("timeout")
        self.state = study.observe(self.state, [self.alert()], START, {}, book, self.read,
                                   lambda: self.now, sleeper=lambda _: None)
        arm = self.state["events"][0]["immediate"]
        self.assertEqual(len(calls), 1)
        self.assertEqual(arm["status"], "skipped")
        self.assertNotIn("entryAt", arm)

    def test_retest_retries_after_candle_decision(self):
        self.now = START+BAR-5000
        self.advance([self.alert()])
        self.state["events"][0]["immediate"]["status"] = "closed"
        self.state["events"][0]["immediate"].update(netBeforeFundingUSDT=0, grossUSDT=0,
                                                       feesUSDT=0, impactUSDT=0, exitAt=self.now)
        self.now = START+2*BAR+1000
        self.rows = [[str(START+BAR), "99", "101", "98", "99", "0", "1"]]
        calls = []
        def book(symbol, minimum):
            calls.append((minimum, self.now))
            if len(calls) == 1:
                raise OSError("transient")
            return dict(at=self.now, observedAt=self.now, bid=99, ask=99.1)
        def sleep(seconds):
            self.now += int(seconds*1000)
        self.state = study.observe(self.state, [], START+2*BAR, {}, book, self.read,
                                   lambda: self.now, sleeper=sleep)
        arm = self.state["events"][0]["retest"]
        self.assertEqual(arm["entryAt"], START+2*BAR+1250)
        self.assertEqual(arm["quoteAttempts"], 2)
        self.assertGreater(calls[1][0], calls[0][0])

    def test_blocking_normal_scan_after_exit_deadline_is_unknown(self):
        self.now = START+30_000
        self.advance([self.alert()])
        # A scan starts at :15:15, before the :15:30 due time, and completes after :20:30.
        self.now = START+21*60_000
        self.book = lambda *args: self.fail("a late book must not infer an exit")
        self.advance()
        arm = self.state["events"][0]["immediate"]
        self.assertEqual(arm["status"], "unknown")
        self.assertNotIn("exitAt", arm)
        self.assertEqual(arm["reason"], "exit quote deadline missed")

    def test_comparison_book_uses_short_socket_timeout(self):
        row = dict(ts=str(START), bids=[["99", "1"]], asks=[["99.1", "1"]])
        payload = json.dumps(dict(code="0", data=[row])).encode()
        with patch.object(radar, "urlopen", return_value=io.BytesIO(payload)) as fetch, \
             patch.object(radar.time, "time", return_value=START/1000):
            quote = radar.short_comparison_book("A-USDT-SWAP", START)
        self.assertEqual(fetch.call_args.kwargs["timeout"], 2)
        self.assertEqual(quote["at"], START)

    def test_skips_gaps_no_retest_and_exit_unknown(self):
        self.now = START+1000
        self.fail_quote = True
        self.advance([self.alert()])
        self.now += study.PROTOCOL["entryWindowMs"]+1
        self.advance()
        self.assertEqual(self.state["events"][0]["immediate"]["status"], "skipped")
        self.now = START+study.PROTOCOL["retestWindowMs"]+1000
        self.advance(errors={"A": "ValueError"})
        self.assertEqual(self.state["events"][0]["retest"]["status"], "unknown")
        self.assertTrue(any("gapAfter" in row for row in self.state["coverage"]))
        self.assertEqual(self.state["coverage"][-1]["errors"], {"A": "ValueError"})

        self.setUp()
        self.now = START+1000
        self.advance([self.alert()])
        self.now += BAR+study.PROTOCOL["exitGraceMs"]+1
        self.advance()
        self.assertEqual(self.state["events"][0]["immediate"]["status"], "unknown")

    def test_no_retest_and_late_quote_not_backdated(self):
        self.now = START+1000
        self.advance([self.alert()])
        self.rows = [[str(START+i*BAR), "99", "99", "98", "99", "0", "1"]
                     for i in range(1, 16)]
        self.now = START+study.PROTOCOL["retestWindowMs"]+1000
        self.advance()
        self.assertEqual(self.state["events"][0]["retest"]["reason"], "no retest")
        self.setUp()
        self.now = START+1000
        self.advance([self.alert()])
        self.rows = [[str(START+BAR), "99", "101", "98", "99", "0", "1"]]
        self.now = START+2*BAR+study.PROTOCOL["entryWindowMs"]+1
        self.advance()
        self.assertEqual(self.state["events"][0]["retest"]["reason"], "retest quote deadline missed")

    def test_capacity_is_separate_from_event_sum_and_exits_free_slots(self):
        self.now = START+1000
        self.advance([self.alert(s) for s in ("D", "C", "B", "A")])
        self.assertEqual([e["immediate"]["account"] for e in self.state["events"]],
                         ["entered", "entered", "capacity", "capacity"])
        self.now += BAR
        self.advance()
        summary = self.state["summary"]["immediate"]
        self.assertEqual(summary["events"]["closed"], 4)
        self.assertEqual(summary["account"]["closed"], 2)
        self.assertEqual(summary["account"]["capacitySkipped"], 2)
        self.assertEqual(len(summary["account"]["topTwoSymbols"]), 2)
        self.assertIn("realizedOnlyMaxDrawdownUSDT", summary["account"])
        self.advance([self.alert("E")])
        self.assertEqual(self.state["events"][-1]["immediate"]["account"], "entered")

    def test_realized_losses_reduce_available_account_capital(self):
        self.now = START+1000
        self.advance([self.alert(s) for s in ("A", "B")])
        self.now += BAR
        calls = []
        def book(symbol, minimum):
            calls.append(symbol)
            return dict(at=self.now, observedAt=self.now, bid=99, ask=160 if len(calls) <= 2 else 99.1)
        self.book = book
        self.advance([self.alert(s) for s in ("D", "E", "F")])
        arms = [e["immediate"] for e in self.state["events"]]
        self.assertTrue(all(a["netBeforeFundingUSDT"] < 0 for a in arms[:2]))
        self.assertEqual([a["account"] for a in arms[2:]], ["entered", "capacity", "capacity"])
        summary = self.state["summary"]["immediate"]["events"]
        self.assertEqual(summary["total"], 5)
        self.assertEqual(summary["statuses"]["closed"], 2)
        self.assertEqual(sum(summary["eventCountsBySymbol"].values()), 5)
        self.assertEqual(sum(summary["eventCountsByDetectionDay"].values()), 5)
        self.assertEqual(self.state["summary"]["pairedCompletedEvents"]["count"], 0)

    def test_entry_spread_stop_uses_later_quote_before_releasing_capacity(self):
        self.now = START+1000
        alerts = [self.alert(s) for s in ("A", "B", "C")]
        calls = []
        def book(symbol, minimum):
            self.now += 1
            calls.append((symbol, minimum, self.now))
            ask = 102 if len(calls) == 1 else 100
            return dict(at=self.now, observedAt=self.now, bid=100, ask=ask)
        self.book = book
        self.advance(alerts)
        arms = [e["immediate"] for e in self.state["events"]]
        self.assertEqual(arms[0]["exitReason"], "entrySpreadStop")
        self.assertGreater(arms[0]["exitAt"], arms[0]["entryAt"])
        self.assertLess(arms[0]["exitPrice"], arms[0]["entryPrice"] * 1.01)
        self.assertEqual([a["account"] for a in arms], ["entered", "entered", "entered"])
        self.assertGreater(arms[1]["entryAt"], arms[0]["exitAt"])
        self.assertGreaterEqual(calls[1][1], arms[0]["entryAt"]+1)

    def test_failed_post_entry_stop_quote_stays_reserved_until_fresh_exit(self):
        self.now = START+1000
        calls = []
        def book(symbol, minimum):
            self.now += 1
            calls.append(minimum)
            if len(calls) == 2:
                raise OSError("no post-entry quote")
            return dict(at=self.now, observedAt=self.now, bid=100,
                        ask=102 if len(calls) == 1 else 100)
        self.book = book
        self.advance([self.alert(s) for s in ("A", "B", "C")])
        arm = self.state["events"][0]["immediate"]
        self.assertEqual(arm["status"], "open")
        self.assertTrue(arm["stopPending"])
        self.assertTrue(arm["stopQuoteUnavailable"])
        self.assertNotIn("exitAt", arm)
        self.assertEqual([e["immediate"]["account"] for e in self.state["events"]],
                         ["entered", "entered", "capacity"])
        wake = study.next_exit_wake(self.state, self.now//1000, self.now//1000+60)
        self.assertIsNotNone(wake)
        self.now += 1000
        self.state = study.observe(self.state, [], None, {}, self.book, self.read,
                                   lambda: self.now, exits_only=True)
        arm = self.state["events"][0]["immediate"]
        self.assertEqual(arm["exitReason"], "entrySpreadStop")
        self.assertGreater(arm["exitAt"], arm["entryAt"])
        self.assertNotIn("stopPending", arm)

    def test_retest_quote_is_fetched_after_signal_is_observed(self):
        self.now = START+BAR-5000
        self.advance([self.alert()])
        self.now = START+2*BAR+1000
        calls = []
        def book(symbol, minimum):
            calls.append((minimum, self.now))
            return dict(at=self.now, observedAt=self.now, bid=99, ask=99.1)
        def read(*args, **kwargs):
            self.now += 5000
            return [[str(START+BAR), "99", "101", "98", "99", "0", "1"]]
        self.book, self.read = book, read
        self.advance()
        self.assertGreaterEqual(len(calls), 2)
        self.assertEqual(self.state["events"][0]["retest"]["entryAt"], START+2*BAR+6000)
        self.assertGreater(calls[-1][1], calls[0][1])
        self.assertGreaterEqual(calls[-1][0], START+2*BAR+6000)

    def test_entry_quote_is_later_than_all_exit_decisions(self):
        self.now = START+1000
        self.advance([self.alert(s) for s in ("A", "B", "C")])
        self.now += BAR
        times = []
        def book(symbol, minimum):
            self.now += 1000
            times.append((symbol, self.now))
            return dict(at=self.now, observedAt=self.now, bid=99, ask=99.1)
        self.book = book
        incoming = self.alert("A", close=START)
        self.advance([incoming])
        arm = self.state["events"][-1]["immediate"]
        self.assertEqual(arm["account"], "entered")
        self.assertEqual(arm["entryAt"], times[-1][1])
        self.assertGreater(arm["entryAt"], max(t for _, t in times[:-1]))

    def test_exit_only_wake_between_normal_samples_keeps_true_hold(self):
        self.now = START+3*60_000
        self.advance([self.alert()])
        self.now = START+15*60_000+15_000
        self.advance()
        self.assertEqual(self.state["events"][0]["immediate"]["status"], "open")
        self.now = START+18*60_000+1000
        self.state = study.observe(self.state, [], None, {}, self.book, self.read,
                                   lambda: self.now, exits_only=True)
        arm = self.state["events"][0]["immediate"]
        self.assertEqual(arm["exitReason"], "hold")
        self.assertGreaterEqual(arm["exitAt"]-arm["entryAt"], BAR)
        self.assertLessEqual(arm["exitAt"]-arm["entryAt"], BAR+study.PROTOCOL["exitGraceMs"])
        self.assertEqual(self.state["events"][0]["retest"]["status"], "waiting")

    def test_wake_scheduler_obeys_regular_scan_boundary_and_retry(self):
        self.now = START+3*60_000
        self.advance([self.alert()])
        target = (START//1000)+15*60+15
        self.assertIsNone(study.next_exit_wake(self.state, START//1000+3*60, target))
        target = START//1000+30*60+15
        wake = study.next_exit_wake(self.state, START//1000+15*60+15, target)
        self.assertEqual(wake, START//1000+18*60+1)
        self.assertEqual(study.next_exit_wake(self.state, wake, target), wake+15)
        self.assertIsNone(study.next_exit_wake(self.state, target, target))

    def test_exit_only_preserves_pending_candidates_and_waiting_retests(self):
        self.now = START+3*60_000
        self.advance([self.alert("A")])
        pending = [self.alert("B")]
        previous = {"shortComparison": self.state, "shortComparisonRegistration": self.marker(),
                    "shortComparisonPending": copy.deepcopy(pending), "alerts": ["unchanged"]}
        self.now += BAR+1000
        result = dict(previous)
        with patch.object(radar, "short_comparison_book", side_effect=self.book), \
             patch.object(radar, "read", side_effect=AssertionError("must not scan")), \
             patch.object(study.time, "time", return_value=self.now/1000):
            radar.advance_short_comparison(result, previous, [], None, {}, exits_only=True)
        self.assertEqual(result["shortComparisonPending"], pending)
        self.assertEqual(result["alerts"], ["unchanged"])
        self.assertEqual(len(result["shortComparison"]["events"]), 1)
        self.assertEqual(result["shortComparison"]["events"][0]["retest"]["status"], "waiting")
        self.assertEqual(result["shortComparison"]["events"][0]["immediate"]["status"], "closed")
        recovered = dict(result)
        with patch.object(radar, "short_comparison_book", side_effect=self.book), \
             patch.object(radar, "read", return_value=[]), \
             patch.object(study.time, "time", return_value=self.now/1000):
            radar.advance_short_comparison(recovered, result, [], START+BAR, {})
        self.assertEqual([e["instrument"] for e in recovered["shortComparison"]["events"]], ["A", "B"])
        self.assertNotIn("shortComparisonPending", recovered)

    def test_fourth_scan_wakes_before_next_job_cutoff(self):
        self.now = START+45*60_000+15_000
        self.advance([self.alert()])
        target = START//1000+3600+165
        wake = study.next_exit_wake(self.state, self.now//1000, target)
        self.assertEqual(wake, START//1000+3600+16)
        self.assertLess(wake, target)
        self.now = START+48*60_000
        self.advance([self.alert("B")])
        self.state["events"][0]["immediate"]["status"] = "closed"
        self.assertIsNone(study.next_exit_wake(self.state, self.now//1000, target))

    def test_stop_is_sampled_not_inferred_from_future_bars(self):
        self.now = START+1000
        self.advance([self.alert()])
        self.now += 1000
        self.book = lambda symbol, minimum: dict(at=self.now, observedAt=self.now, bid=101, ask=102)
        self.advance()
        arm = self.state["events"][0]["immediate"]
        self.assertEqual(arm["exitReason"], "sampledStop")
        self.assertEqual(arm["exitAt"], self.now)

    def test_existing_feed_preserved_on_universe_and_quote_failure(self):
        previous = {"shortComparison": self.state, "shortComparisonRegistration": self.marker(),
                    "alerts": [{"instrument": "OLD", "closedAt": 1}]}
        with patch.object(radar, "market_trend", return_value={"closedAt": START}), \
             patch.object(radar, "universe", side_effect=ValueError), \
             patch.object(study.time, "time", return_value=(START+1000)/1000):
            result = radar.report(previous)
        self.assertEqual(result["alerts"], previous["alerts"])
        self.assertEqual(result["shortComparison"]["coverage"][-1]["errors"]["universe"], "ValueError")
        self.assertEqual(previous["shortComparison"]["coverage"], [])

    def test_protocol_error_preserves_study_and_pending_alert(self):
        old = copy.deepcopy(self.state)
        old["protocol"]["stopPct"] = 0.02
        result = {}
        self.now = START+1000
        radar.advance_short_comparison(result, {"shortComparison": old}, [self.alert()], START, {})
        self.assertEqual(result["shortComparison"], old)
        self.assertEqual(len(result["shortComparisonPending"]), 1)
        self.assertEqual(result["shortComparisonError"], "ValueError")

    def marker(self):
        return {"registeredAt": self.state["registeredAt"], "protocol": self.state["protocol"]}

    def test_archived_comparison_keeps_scanner_and_refuses_new_entries_after_restart(self):
        self.now = START+1000
        original = self.alert()
        old = dict(instrument="OLD", closedAt=START-BAR, complete=True)
        previous = {"shortComparison": self.state, "shortComparisonRegistration": self.marker(),
                    "alerts": [old], "cursors": {}}
        with patch.object(radar, "market_trend", return_value={"closedAt": START}), \
             patch.object(radar, "universe", return_value=["A"]), \
             patch.object(radar, "scan", return_value=[original]), \
             patch.object(radar, "measure"), \
             patch.object(radar, "short_comparison_book", side_effect=self.book), \
             patch.object(study.time, "time", return_value=self.now/1000):
            result = radar.report(previous)
            self.assertEqual(len(result["alerts"]), 2)
            self.assertEqual(result["alerts"][0], old)
            self.assertEqual(result["shortComparison"]["events"], [])
            restarted = radar.report(json.loads(json.dumps(result)))
        self.assertEqual(restarted["shortComparison"]["events"], [])
        self.assertEqual(restarted["entryPolicy"], result["entryPolicy"])

    def test_radar_archive_keeps_primary_direction_and_manages_open_arms(self):
        quote = dict(at=START, observedAt=START, bid=101, ask=102)
        selling = dict(buying=False, selling=True)
        slow = dict(side="short", entry=100, observedAt=START-BAR, quantity=1,
                    remaining=1, stop=101, target=97, fills=[])
        arm = dict(closedCount=0, realizedBeforeFundingUSDT=0, position=slow)
        state = dict(position={"bid": 100, "observedAt": START-BAR},
                     entryComparison={name:copy.deepcopy(arm)
                                      for name in ("breadth", "pullback", "slowShort")})
        with patch.object(radar, "hour_pressure", return_value=selling), \
             patch.object(radar, "book", return_value=quote), \
             patch.object(radar.time, "time", return_value=START/1000):
            radar.market_trend(state, START)
            self.assertEqual(state["daytrader"]["position"]["side"], "short")
            self.assertEqual(state["trades"][-1]["exitReason"], "stop")
            for name in ("breadth", "pullback", "slowShort"):
                self.assertEqual(state["entryComparison"][name]["closedCount"], 1)
            radar.market_trend(state, START+BAR)
            self.assertNotIn("position", state)
            self.assertTrue(all("position" not in state["entryComparison"][name]
                                for name in ("breadth", "pullback", "slowShort")))
            self.assertEqual(len(state["entryComparison"]["journal"]), 2)

    def test_archived_observations_complete_existing_horizons_without_new_entries(self):
        rows = [[str(t), "100", "100", "100", "100", "1"]
                for t in range(START-60_000, START+16*BAR, 60_000)]
        old = dict(detectedAt=START, direct={"entry":{"observedAt":START,"bid":100}})
        new = dict(detectedAt=START+16*BAR)
        with patch.object(radar.time, "time", return_value=(START+16*BAR)/1000), \
             patch.object(radar, "read", return_value=rows), \
             patch.object(radar, "book", side_effect=AssertionError):
            radar.measure("BTC-USDT-SWAP", [old, new])
        self.assertTrue(old["complete"])
        self.assertIn("240", old["direct"]["minutes"])
        self.assertNotIn("retest", old)
        self.assertNotIn("direct", new)


    def test_retry_coverage_retains_failed_and_recovered_scan(self):
        self.now = START+1000
        self.advance(errors={"A": "ValueError"}, end=START)
        self.advance(end=START)
        self.assertEqual([row["errors"] for row in self.state["coverage"]],
                         [{"A": "ValueError"}, {}])

    def test_post_window_records_partial_tail_and_matures_open_event(self):
        end = study.PROTOCOL["end"]
        self.now = end-4*BAR+1000
        self.advance([self.alert()])
        before = copy.deepcopy(self.state["coverage"])
        self.assertEqual(before[-1], {"close": end-4*BAR, "errors": {}})
        self.state = json.loads(json.dumps(self.state))
        self.now = end+BAR+1000
        self.advance(errors={"A": "ValueError"})
        self.assertEqual(self.state["coverage"], before + [
            {"close": end, "gapAfter": end-4*BAR}])
        self.assertEqual(self.state["events"][0]["immediate"]["status"], "unknown")
        self.assertEqual(self.state["events"][0]["immediate"]["account"], "entered")
        self.assertEqual(self.state["events"][0]["retest"]["status"], "waiting")
        self.now = end+study.PROTOCOL["retestWindowMs"]+1000
        self.advance()
        self.assertEqual(self.state["events"][0]["retest"]["status"], "unknown")
        self.assertEqual(self.state["coverage"], before + [
            {"close": end, "gapAfter": end-4*BAR}])

    def test_whole_window_outage_and_post_window_restart_are_idempotent(self):
        end = study.PROTOCOL["end"]
        self.now = end+BAR+1000
        self.state = study.observe(self.state, [], None, {}, self.book, self.read,
                                   lambda: self.now, exits_only=True)
        self.assertEqual(self.state["coverage"], [])
        self.advance()
        expected = [{"close": end, "gapAfter": START-BAR}]
        self.assertEqual(self.state["coverage"], expected)
        for offset in (BAR, 2*BAR):
            self.state = json.loads(json.dumps(self.state))
            self.now = end+offset+1000
            self.advance()
            self.assertEqual(self.state["coverage"], expected)

    def test_post_window_does_not_add_gap_after_observed_end(self):
        end = study.PROTOCOL["end"]
        self.now = end+1000
        self.advance(end=end)
        before = copy.deepcopy(self.state["coverage"])
        self.now = end+BAR+1000
        self.advance()
        self.assertEqual(self.state["coverage"], before)
        self.assertEqual(before[-1], {"close": end, "errors": {}})

    def test_transient_study_failure_preserves_marker_and_replays_candidate(self):
        self.now = START+1000
        previous = {"shortComparison": self.state, "shortComparisonRegistration": self.marker()}
        failed = {}
        with patch.object(radar, "observe_short_comparison", side_effect=ValueError):
            radar.advance_short_comparison(failed, previous, [self.alert()], START, {})
        self.assertEqual(failed["shortComparisonRegistration"], self.marker())
        self.assertEqual(len(failed["shortComparisonPending"]), 1)
        recovered = {}
        with patch.object(radar, "short_comparison_book", side_effect=self.book), \
             patch.object(radar, "read", side_effect=self.read), \
             patch.object(study.time, "time", return_value=self.now/1000):
            radar.advance_short_comparison(recovered, failed, [], START, {})
        self.assertEqual(len(recovered["shortComparison"]["events"]), 1)
        self.assertNotIn("shortComparisonPending", recovered)

    def test_unknown_exit_reserves_capacity_and_missing_study_never_reregisters(self):
        self.now = START+1000
        self.advance([self.alert(s) for s in ("A", "B", "C")])
        self.now += BAR+study.PROTOCOL["exitGraceMs"]+1
        self.advance([self.alert("D")])
        self.assertEqual(self.state["events"][-1]["immediate"]["account"], "capacity")
        self.assertEqual(self.state["summary"]["immediate"]["account"]["unknown"], 2)
        result = {}
        radar.advance_short_comparison(result, {"shortComparisonRegistration": self.marker()},
                                       [self.alert("E")], START, {})
        self.assertNotIn("shortComparison", result)
        self.assertEqual(result["shortComparisonError"], "ValueError")
        self.assertEqual(len(result["shortComparisonPending"]), 1)


if __name__ == "__main__":
    unittest.main()
