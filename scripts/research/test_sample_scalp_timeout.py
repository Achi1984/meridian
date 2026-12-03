import json
import tempfile
import unittest
from copy import deepcopy
from pathlib import Path
from unittest.mock import patch

import btc_scalp_paper as bot
import sample_scalp_timeout as follow


class TimeoutObserverTest(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        for key in ("OUTPUT", "PRIOR"):
            self.enterContext(patch.object(follow.publisher, key, Path(directory.name) / key))
        self.close = 30_000_000 * bot.M
        self.target = self.close + 10*bot.M
        self.deadline = self.target + 2*bot.M
        self.entry = dict(side=-1,signalClose=self.close,timely=True,
                          observedAt=self.close+1100,at=self.close+900,
                          decisionAt=self.close+800,bid=100.,ask=100.1)
        self.initial = dict(start=self.close-100*bot.M, cursor=self.close, asOf=self.close,
                            balance=1001., closed=0, trades=[], quoteAudit={
                                "prospectiveStart":self.close-bot.M, "last":self.entry,
                                "observations":[self.entry], "signals":[self.entry], "samples":1})
        follow.publisher.OUTPUT.write_text(json.dumps(self.initial))
        self.current = deepcopy(self.initial)
        self.clock = self.close + 2500
        self.enterContext(patch.object(follow.time, "time", side_effect=lambda: self.clock/1000))
        self.sleep = self.enterContext(patch.object(follow.time, "sleep", side_effect=self.advance))
        self.quote = dict(at=self.target+500,observedAt=self.target+850,bid=99.,ask=99.1)
        self.forward_quote = dict(at=self.close+bot.M+800,
                                  observedAt=self.close+bot.M+900,bid=100.,ask=100.1)
        self.bars = {}
        self.enterContext(patch.object(follow, "candles", side_effect=self.fetch_candles))
        self.book = self.enterContext(patch.object(follow,"book",return_value=self.quote))
        self.restore = self.enterContext(patch.object(follow.publisher,"restore",side_effect=lambda repo:
                                              follow.publisher.PRIOR.write_text(json.dumps(self.current))))
        self.publish = self.enterContext(patch.object(follow.publisher,"publish",return_value="commit"))

    def advance(self, seconds):
        self.clock += round(seconds*1000)

    def fetch_candles(self, start, end):
        if end == self.close:
            return {stamp:(100.,101.,99.,100.,1.)
                    for stamp in range(self.close-21*bot.M,self.close,bot.M)}
        return {start:self.bars.get(end,(100.,101.,99.,100.,1.))}

    def test_waits_for_current_signal_updates_only_quote_evidence(self):
        self.current["otherUpdate"] = "preserved"
        self.assertEqual(follow.follow_up("o/r", self.entry, self.deadline),"commit")
        self.assertEqual(self.sleep.call_count,8)
        self.book.assert_called_once_with("BTC-USDT-SWAP",self.target+1)
        saved = json.loads(follow.publisher.OUTPUT.read_bytes())
        baseline = {k:v for k,v in saved.items() if k != "quoteAudit"}
        self.assertEqual(baseline,{k:v for k,v in self.current.items() if k != "quoteAudit"})
        extra = saved["quoteAudit"]["observations"][-1]
        self.assertEqual(extra,dict(signalClose=self.target,forSignalClose=self.close,
                                    source=bot.TARGETED_EXIT,timely=True,**self.quote))
        self.assertEqual(saved["quoteAudit"]["samples"],1)
        journal = saved["quoteAudit"]["forwardObservationJournal"]
        self.assertEqual(journal["counters"]["evaluated"],follow.FORWARD_BAR_LIMIT)
        self.assertEqual(journal["counters"]["barRequests"],follow.FORWARD_BAR_LIMIT)
        self.assertEqual(journal["observations"],[])
        state = json.loads(json.dumps(saved))
        state["trades"] = [dict(reason="timeout",at=self.close,exitBar=self.target-bot.M,
                                side=-1,entry=100.,exit=99.15,pnl=.5)]
        comparison = bot.quote_round_trip_comparison(state)
        self.assertEqual((comparison["eligibleClosedTrades"],comparison["paired"],comparison["observedExecutions"]),(1,1,0))
        self.assertAlmostEqual(comparison["quoteBasedNetUSDT"],100-99.1-bot.FEE*(100+99.1))
        self.assertEqual(comparison["coverageMode"],"opportunistic_entries_with_targeted_timeout_exits")
        self.assertEqual(follow.follow_up("o/r", self.entry, self.deadline),"timeout already sampled")
        self.book.assert_called_once()
        self.publish.assert_called_once()

    def test_intervening_breakout_is_sampled_at_its_close_only(self):
        bar_close = self.close + bot.M
        self.bars[bar_close] = (100.,102.,99.,101.5,3.)
        self.book.side_effect = [self.forward_quote,self.quote]

        self.assertEqual(follow.follow_up("o/r",self.entry,self.deadline),"commit")

        saved = json.loads(follow.publisher.OUTPUT.read_bytes())
        audit = saved["quoteAudit"]
        self.assertEqual(len(audit["observations"]),2)
        journal = audit["forwardObservationJournal"]
        self.assertEqual(journal["observations"],[dict(
            entrySignalClose=self.close,barClose=bar_close,
            decisionAt=bar_close+750,side=1,at=self.forward_quote["at"],
            observedAt=self.forward_quote["observedAt"],bid=100.,ask=100.1)])
        self.assertEqual(journal["counters"]["evaluated"],follow.FORWARD_BAR_LIMIT)
        self.assertEqual(journal["counters"]["quoteRequests"],1)
        self.assertEqual(journal["counters"]["missed"],0)
        self.assertEqual(self.book.call_args_list[0].args,("BTC-USDT-SWAP",bar_close+750))
        self.assertEqual(self.book.call_args_list[-1].args,("BTC-USDT-SWAP",self.target+1))

    def test_late_bar_is_a_gap_not_a_later_quote(self):
        bar_close = self.close + bot.M
        original = self.fetch_candles

        def delayed(start, end):
            rows = original(start, end)
            if end == bar_close:
                self.clock += 10_001
            return rows

        with patch.object(follow,"candles",side_effect=delayed):
            self.assertEqual(follow.follow_up("o/r",self.entry,self.deadline),"commit")

        journal = json.loads(follow.publisher.OUTPUT.read_bytes())["quoteAudit"]["forwardObservationJournal"]
        self.assertEqual(journal["counters"]["missed"],1)
        self.assertEqual(journal["gaps"][0],dict(
            entrySignalClose=self.close,barClose=bar_close,reason="bar_received_late"))
        self.book.assert_called_once_with("BTC-USDT-SWAP",self.target+1)

    def test_invalid_breakout_quote_is_rejected_without_backfill(self):
        bar_close = self.close + bot.M
        self.bars[bar_close] = (100.,102.,99.,101.5,3.)
        late_quote = dict(at=bar_close+9000,observedAt=bar_close+10_001,
                          bid=100.,ask=100.1)
        self.book.side_effect = [late_quote,self.quote]

        self.assertEqual(follow.follow_up("o/r",self.entry,self.deadline),"commit")

        journal = json.loads(follow.publisher.OUTPUT.read_bytes())["quoteAudit"]["forwardObservationJournal"]
        self.assertEqual(journal["counters"]["rejected"],1)
        self.assertEqual(journal["observations"],[])
        self.assertEqual(journal["gaps"][0],dict(
            entrySignalClose=self.close,barClose=bar_close,
            reason="quote_not_timely_or_valid"))

    def test_forward_quote_budget_is_bounded_and_timeout_stays_last(self):
        for index in range(1,follow.FORWARD_BAR_LIMIT+1):
            bar_close = self.close + index*bot.M
            self.bars[bar_close] = (100.,101.+index,99.,100.+index+.5,3.)

        def timely_book(symbol, minimum):
            if minimum == self.target+1:
                return self.quote
            return dict(at=minimum+50,observedAt=minimum+100,bid=100.,ask=100.1)

        self.book.side_effect = timely_book
        self.assertEqual(follow.follow_up("o/r",self.entry,self.deadline),"commit")

        journal = json.loads(follow.publisher.OUTPUT.read_bytes())["quoteAudit"]["forwardObservationJournal"]
        self.assertEqual(journal["requestBudget"]["bars"],7)
        self.assertEqual(journal["requestBudget"]["quotes"],4)
        self.assertEqual(journal["counters"]["barRequests"],7)
        self.assertEqual(journal["counters"]["quoteRequests"],4)
        self.assertEqual(journal["counters"]["quota"],3)
        self.assertEqual(len(journal["observations"]),4)
        self.assertEqual(self.book.call_args_list[-1].args,("BTC-USDT-SWAP",self.target+1))

    def test_duplicate_publication_does_not_duplicate_quotes_or_work(self):
        self.assertEqual(follow.follow_up("o/r",self.entry,self.deadline),"commit")
        saved = json.loads(follow.publisher.OUTPUT.read_bytes())
        self.current = saved
        follow.publisher.OUTPUT.write_text(json.dumps(saved))
        self.book.reset_mock()
        self.sleep.reset_mock()
        self.publish.reset_mock()

        self.assertEqual(follow.follow_up("o/r",self.entry,self.deadline),"timeout already sampled")
        self.book.assert_not_called()
        self.sleep.assert_not_called()
        self.publish.assert_not_called()

    def test_restart_does_not_duplicate_a_forward_quote(self):
        bar_close = self.close + bot.M
        self.bars[bar_close] = (100.,102.,99.,101.5,3.)
        self.book.side_effect = [self.forward_quote,self.quote]
        self.assertEqual(follow.follow_up("o/r",self.entry,self.deadline),"commit")

        saved = json.loads(follow.publisher.OUTPUT.read_bytes())
        self.current = deepcopy(saved)
        self.current["quoteAudit"]["observations"] = [self.entry]
        follow.publisher.OUTPUT.write_text(json.dumps(self.current))
        self.book.reset_mock()
        self.book.side_effect = None
        self.book.return_value = self.quote

        self.assertEqual(follow.follow_up("o/r",self.entry,self.deadline),"commit")

        journal = json.loads(follow.publisher.OUTPUT.read_bytes())["quoteAudit"]["forwardObservationJournal"]
        self.assertEqual(len(journal["observations"]),1)
        self.assertEqual(journal["counters"]["overlaps"],1)
        self.assertEqual(journal["counters"]["quoteRequests"],1)
        self.book.assert_called_once_with("BTC-USDT-SWAP",self.target+1)

    def test_no_signal_stale_receipt_budget_or_old_attempt_never_samples(self):
        for receipt,now,deadline in [(None,self.clock,self.deadline),
                                     ({**self.entry,"side":0},self.clock,self.deadline),
                                     (self.entry,self.clock,self.target+9000),
                                     (self.entry,self.target+10001,self.deadline),
                                     ({**self.entry,"observedAt":self.close+1500},self.clock,self.deadline)]:
            self.clock = now
            follow.follow_up("o/r",receipt,deadline)
        self.sleep.assert_not_called()
        self.book.assert_not_called()
        self.restore.assert_not_called()
        self.publish.assert_not_called()

    def test_exact_or_late_exit_receipt_cannot_be_published(self):
        for at,observed in [(self.target,self.target+801),(self.target+1,self.target+10001),
                            (self.target+900,self.target+801)]:
            self.clock=self.target+751
            self.book.return_value={**self.quote,"at":at,"observedAt":observed}
            follow.follow_up("o/r",self.entry,self.deadline)
        self.assertEqual(self.restore.call_count,3)
        self.assertEqual(self.publish.call_count,3)
        saved = json.loads(follow.publisher.OUTPUT.read_bytes())
        self.assertEqual(len(saved["quoteAudit"]["observations"]),1)
        self.assertEqual(saved["quoteAudit"]["forwardObservationJournal"]["counters"]["missed"],7)

    def test_concurrent_exit_or_lost_entry_does_not_overwrite(self):
        self.current["quoteAudit"]["observations"].append(
            dict(signalClose=self.target,side=0,timely=True,**self.quote))
        self.assertEqual(follow.follow_up("o/r",self.entry,self.deadline),"commit")
        self.current["quoteAudit"]["observations"].clear()
        saved = json.loads(follow.publisher.OUTPUT.read_bytes())
        saved["quoteAudit"]["observations"] = [self.entry]
        follow.publisher.OUTPUT.write_text(json.dumps(saved))
        self.assertEqual(follow.follow_up("o/r",self.entry,self.deadline),
                         "entry no longer matches the durable cohort")
        self.publish.assert_called_once()

    def test_fresh_entry_receipt_not_reused_after_collector_error(self):
        with patch.object(bot,"candles",side_effect=OSError("test")):
            self.assertIsNone(bot.observe_quote(self.initial))
        self.assertEqual(self.initial["quoteAudit"]["last"],self.entry)
        follow.follow_up("o/r",None,self.deadline)
        self.book.assert_not_called()

    def test_targeted_quote_requires_matching_entry_and_strict_venue_stamp(self):
        sample=dict(signalClose=self.target,forSignalClose=self.close,source=bot.TARGETED_EXIT,
                    timely=True,**self.quote)
        self.assertIsNone(bot.observed_quote([sample],self.target,exit_for=self.close-bot.M))
        self.assertIsNone(bot.observed_quote([{**sample,"at":self.target}],self.target,exit_for=self.close))
        self.assertIsNone(bot.observed_quote([sample],self.target,side=1))
