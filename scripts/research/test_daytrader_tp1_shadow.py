import copy
import unittest
from pathlib import Path
from unittest.mock import patch

import daytrader_tp1_shadow as shadow
import short_radar as radar

BASE = 1_800_000_000_000


def quote(at, bid, ask):
    return {"at": at, "observedAt": at, "bid": bid, "ask": ask}


def primary(bot, direction, bar, q, decision_at=None):
    old = bot.get("position")
    registered = shadow.register(bot, bar)
    with patch.object(radar, "book", return_value=q):
        radar.daytrader(bot, direction, bar)
    shadow.after_primary(bot, old, registered, decision_at)


class ShadowTest(unittest.TestCase):
    def test_primary_and_shadow_share_fee_basis(self):
        self.assertEqual(radar.DAY_FEE, shadow.FEE)
        self.assertEqual(radar.DAY_FEE, shadow.PROTOCOL["feePerSide"])
        self.assertEqual(radar.DAY_FEE, 0.0008)

    def seeded(self, side):
        bot = {}
        shadow.register(bot, BASE-1)
        entry = quote(BASE, 100, 100)
        tp1 = quote(BASE+radar.BAR, 101.2, 101.3) if side == "long" else quote(
            BASE+radar.BAR, 98.7, 98.8)
        primary(bot, side, BASE, entry)
        primary(bot, side, BASE+radar.BAR, tp1)
        return bot, bot["tp1ShadowStudy"]["cohorts"][0]

    def test_sampled_stop_gap_uses_remaining_quantity_and_direction(self):
        for side in ("long", "short"):
            with self.subTest(side=side):
                bot, _ = self.seeded(side)
                pos = bot["position"]
                stop = pos["stop"]
                size = pos["quantity"] * pos["remaining"]
                price = stop - 1 if side == "long" else stop + 1
                primary(bot, side, BASE+2*radar.BAR, quote(BASE+2*radar.BAR, price, price))
                tp1, exit_fill = bot["trades"][-1]["fills"]
                self.assertNotIn("grossStopGapUSDT", tp1)
                self.assertEqual(exit_fill["activeStopPrice"], stop)
                self.assertAlmostEqual(exit_fill["grossStopGapUSDT"], size)

    def test_legacy_and_initial_registration_do_not_infer_entry(self):
        bot = {}
        primary(bot, "long", BASE, quote(BASE, 100, 100))
        primary(bot, "long", BASE+radar.BAR, quote(BASE+radar.BAR, 101.2, 101.3))
        self.assertEqual(bot["tp1ShadowStudy"]["cohorts"], [])
        self.assertIsNone(bot["tp1ShadowStudy"]["eligiblePositionId"])

    def test_long_short_and_tp2_after_shadow_close_are_matched_once(self):
        for side in ("long", "short"):
            with self.subTest(side=side):
                bot, c = self.seeded(side)
                due = c["nextDue"]
                stop_quote = quote(due, 99.9, 100.1)
                primary_before = copy.deepcopy(bot["position"])
                with patch.object(radar, "book", return_value=stop_quote) as fetch:
                    shadow.observe(bot, radar.book, lambda: due)
                    shadow.observe(bot, radar.book, lambda: due)
                self.assertEqual(fetch.call_count, 1)
                self.assertEqual(bot["position"], primary_before)
                self.assertEqual(c["status"], "closed")
                self.assertEqual(c["shadowFills"][0]["price"],
                                 stop_quote["bid" if side == "long" else "ask"])
                later = BASE+2*radar.BAR
                tp2 = quote(later, 102.2, 102.3) if side == "long" else quote(later, 97.7, 97.8)
                primary(bot, side, later, tp2)
                end = BASE+3*radar.BAR
                close = quote(end, 100, 100)
                primary(bot, side, end, close)
                self.assertEqual([f["reason"] for f in c["primaryFills"]], ["tp2", "stop"])
                self.assertEqual(len(c["shadowFills"]), 1)
                self.assertEqual(c["comparison"]["status"], "matched")
                self.assertEqual(c["comparison"]["funding"], "unknown")
                self.assertAlmostEqual(sum(f["fraction"] for f in c["primaryFills"]), .6)
                self.assertAlmostEqual(sum(f["fraction"] for f in c["shadowFills"]), .6)
                self.assertEqual(bot["closedCount"], 1)

    def test_primary_tp2_is_mirrored_only_while_shadow_is_open(self):
        bot, c = self.seeded("long")
        t = BASE+2*radar.BAR
        primary(bot, "long", t, quote(t, 102.2, 102.3))
        self.assertEqual([f["reason"] for f in c["shadowFills"]], ["tp2"])
        self.assertEqual(c["shadowRemaining"], .3)
        self.assertEqual(c["stop"], bot["position"]["stop"])
        now = t+shadow.INTERVAL
        shadow.observe(bot, lambda *_: quote(now, 99, 99.1), lambda: now)
        self.assertEqual([f["fraction"] for f in c["shadowFills"]], [.3, .3])

    def test_quote_must_follow_due_slot_and_latest_stop_adjustment(self):
        bot, c = self.seeded("long")
        t = BASE+2*radar.BAR
        primary(bot, "long", t, quote(t, 102.2, 102.3), t+5000)
        self.assertEqual(c["stopEffectiveAt"], t+5000)
        now = t+6000
        stale = {"at": t+4000, "observedAt": now, "bid": 99, "ask": 99.1}
        shadow.observe(bot, lambda *_: stale, lambda: now)
        self.assertEqual(c["status"], "open")
        self.assertEqual(c["coverage"]["records"][-1]["status"], "missed")
        due = c["nextDue"]
        early = {"at": due-1, "observedAt": due, "bid": 99, "ask": 99.1}
        shadow.observe(bot, lambda *_: early, lambda: due)
        self.assertEqual(c["status"], "open")
        self.assertEqual(c["coverage"]["records"][-1]["status"], "missed")
        due = c["nextDue"]
        shadow.observe(bot, lambda *_: quote(due, 99, 99.1), lambda: due)
        self.assertEqual(c["status"], "closed")
        self.assertEqual(c["coverage"]["records"][-1]["status"], "observed")

    def test_stale_missed_gap_retry_and_persisted_state(self):
        bot, c = self.seeded("short")
        due = c["nextDue"]
        now = due + 2*shadow.INTERVAL
        stale = quote(now-20_000, 99, 99.1)
        shadow.observe(bot, lambda *_: stale, lambda: now)
        restored = copy.deepcopy(bot)
        c = restored["tp1ShadowStudy"]["cohorts"][0]
        self.assertEqual(c["coverage"]["expected"], 3)
        self.assertEqual(c["coverage"]["missed"], 3)
        self.assertEqual(c["status"], "open")
        shadow.observe(restored, lambda *_: self.fail("duplicate fetch"), lambda: now)
        later = c["nextDue"]
        shadow.observe(restored, lambda *_: quote(later, 99, 99.1), lambda: later)
        self.assertEqual((c["coverage"]["expected"], c["coverage"]["observed"]), (4, 1))
        self.assertTrue(c["comparison"]["gapped"])
        self.assertEqual(c["coverage"]["records"][-1]["decisionAt"], later)

    def test_mutated_primary_fill_is_unmatched(self):
        bot, c = self.seeded("long")
        t = BASE+2*radar.BAR
        primary(bot, "long", t, quote(t, 102.2, 102.3))
        bot["position"]["fills"][1]["price"] += 1
        t += radar.BAR
        primary(bot, "long", t, quote(t, 100, 100))
        self.assertEqual(c["comparison"]["status"], "unmatched")
        self.assertEqual(c["comparison"]["reason"], "primary_baseline_changed")

    def test_outage_and_missing_quantity_are_explicit(self):
        bot, c = self.seeded("long")
        due = c["nextDue"]
        def unavailable(*_):
            raise TimeoutError("offline")
        shadow.observe(bot, unavailable, lambda: due)
        self.assertEqual(c["coverage"]["records"][-1]["errorType"], "TimeoutError")
        self.assertEqual(c["coverage"]["missed"], 1)
        c["status"] = "closed"
        c["primaryClosed"] = True
        c["primaryFills"] = [{"price": 100, "fraction": .3}]
        c["shadowFills"] = [{"price": 100, "fraction": .6}]
        shadow._comparison(c)
        self.assertEqual(c["comparison"]["reason"], "remainder_quantity_mismatch")
        self.assertTrue(c["comparison"]["gapped"])

    def test_primary_sampling_accounts_for_overdue_checks_without_fetching(self):
        bot, c = self.seeded("long")
        due = c["nextDue"]
        shadow.miss_overdue(bot, due+shadow.INTERVAL)
        shadow.miss_overdue(bot, due+shadow.INTERVAL)
        self.assertEqual((c["coverage"]["expected"], c["coverage"]["missed"]), (2, 2))
        self.assertEqual(c["coverage"]["records"][0]["reason"], "no_observation")
        self.assertEqual(c["nextDue"], due+2*shadow.INTERVAL)

    def test_primary_quote_delay_records_due_checks_before_close_or_failure(self):
        for unavailable in (False, True):
            with self.subTest(unavailable=unavailable):
                bot, c = self.seeded("long")
                due = c["nextDue"]
                now = [due-1000]
                state = {"daytrader": bot}

                def delayed_book(*_):
                    now[0] = due + 2*shadow.INTERVAL
                    if unavailable:
                        raise TimeoutError("offline")
                    return quote(now[0], 99, 99.1)

                with patch.object(radar, "hour_pressure", side_effect=ValueError), \
                     patch.object(radar, "observe_volume_filter"), \
                     patch.object(radar, "compare_entries"), \
                     patch.object(radar.time, "time", side_effect=lambda: now[0]/1000), \
                     patch.object(radar, "book", side_effect=delayed_book):
                    radar.market_trend(state, BASE+2*radar.BAR)
                    if unavailable:
                        radar.market_trend(state, BASE+2*radar.BAR)

                self.assertEqual(c["coverage"]["expected"], 3)
                self.assertEqual(c["coverage"]["missed"], 3)
                self.assertEqual(c["coverage"]["records"][0]["decisionAt"], now[0])
                self.assertEqual(c["coverage"]["records"][0]["reason"],
                                 "no_observation")
                self.assertEqual(c["status"], "open" if unavailable else "closed")
                self.assertTrue(c["comparison"]["gapped"])
                if unavailable:
                    self.assertEqual(bot["quoteStatus"], "unavailable")
                    self.assertEqual(c["comparison"]["status"], "unmatched")
                else:
                    self.assertEqual(c["comparison"]["status"], "matched")
                    self.assertEqual(bot["closedCount"], 1)

    def test_primary_processing_exception_still_accounts_elapsed_checks(self):
        bot, c = self.seeded("long")
        due = c["nextDue"]
        now = [due-1000]

        def delayed_book(*_):
            now[0] = due+shadow.INTERVAL
            return quote(now[0], 99, 99.1)

        with patch.object(radar, "hour_pressure", side_effect=ValueError), \
             patch.object(radar, "observe_volume_filter"), \
             patch.object(radar, "compare_entries"), \
             patch.object(radar.time, "time", side_effect=lambda: now[0]/1000), \
             patch.object(radar, "book", side_effect=delayed_book), \
             patch.object(radar, "apply_day_quote", side_effect=RuntimeError):
            with self.assertRaises(RuntimeError):
                radar.market_trend({"daytrader": bot}, BASE+2*radar.BAR)
        self.assertEqual((c["coverage"]["expected"], c["coverage"]["missed"]), (2, 2))
        self.assertEqual(c["status"], "open")

    def test_primary_stop_effectiveness_uses_decision_not_earlier_receipt(self):
        bot, c = self.seeded("long")
        decision = BASE+2*radar.BAR+2000
        received = decision-1000
        with patch.object(radar, "hour_pressure", side_effect=ValueError), \
             patch.object(radar, "observe_volume_filter"), \
             patch.object(radar, "compare_entries"), \
             patch.object(radar.time, "time", return_value=decision/1000), \
             patch.object(radar, "book", return_value=quote(received, 102.2, 102.3)):
            radar.market_trend({"daytrader": bot}, BASE+2*radar.BAR)
        self.assertEqual(bot["position"]["markAt"], received)
        self.assertEqual(c["stopEffectiveAt"], decision)
        self.assertEqual(c["stop"], bot["position"]["stop"])

    def test_request_spanning_later_slots_records_gaps_even_on_close_or_failure(self):
        for unavailable in (False, True):
            with self.subTest(unavailable=unavailable):
                bot, c = self.seeded("long")
                due = c["nextDue"]
                now = [due+59_000]

                def delayed_book(*_):
                    now[0] = due+2*shadow.INTERVAL
                    if unavailable:
                        raise TimeoutError("offline")
                    return quote(now[0], 99, 99.1)

                shadow.observe(bot, delayed_book, lambda: now[0])
                coverage = c["coverage"]
                self.assertEqual(coverage["expected"], 3)
                self.assertEqual(coverage["observed"], 0 if unavailable else 1)
                self.assertEqual(coverage["missed"], 3 if unavailable else 2)
                self.assertEqual(coverage["records"][0]["missedDuringRequest"], 2)
                self.assertEqual(c["nextDue"], due+3*shadow.INTERVAL)
                self.assertEqual(c["status"], "open" if unavailable else "closed")
                self.assertTrue(c["comparison"]["gapped"])
                restored = copy.deepcopy(bot)
                shadow.observe(restored, lambda *_: self.fail("duplicate fetch"), lambda: now[0])
                self.assertEqual(restored["tp1ShadowStudy"]["cohorts"][0]["coverage"], coverage)

    def test_wakes_respect_target_and_workflow_cas(self):
        bot, c = self.seeded("long")
        now = c["nextDue"]//1000-1
        self.assertEqual(shadow.next_wake(bot["tp1ShadowStudy"], now, now+10), now+1)
        self.assertIsNone(shadow.next_wake(bot["tp1ShadowStudy"], now, now+1))
        workflow = (Path(__file__).parents[2]/".github/workflows/short-radar.yml").read_text()
        wait = workflow.split("          wait_for_exits() {", 1)[1].split(
            "          for sample in", 1)[0]
        self.assertIn('--comparison-exits-only > report.json\n                publish', wait)
        self.assertIn('--shadow-exits-only > report.json\n                publish', wait)
        self.assertIn('if [[ "$finish_when_clear" == 1 ]]; then break; fi', wait)
        self.assertIn('timeout-minutes: 90', workflow)


if __name__ == "__main__":
    unittest.main()
