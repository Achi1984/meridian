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
        self.book = self.enterContext(patch.object(follow,"book",return_value=self.quote))
        self.restore = self.enterContext(patch.object(follow.publisher,"restore",side_effect=lambda repo:
                                              follow.publisher.PRIOR.write_text(json.dumps(self.current))))
        self.publish = self.enterContext(patch.object(follow.publisher,"publish",return_value="commit"))

    def advance(self, seconds):
        self.clock += round(seconds*1000)

    def test_waits_for_current_signal_updates_only_quote_evidence(self):
        self.current["otherUpdate"] = "preserved"
        self.assertEqual(follow.follow_up("o/r", self.entry, self.deadline),"commit")
        self.sleep.assert_called_once()
        self.book.assert_called_once_with("BTC-USDT-SWAP",self.target+1)
        saved = json.loads(follow.publisher.OUTPUT.read_bytes())
        baseline = {k:v for k,v in saved.items() if k != "quoteAudit"}
        self.assertEqual(baseline,{k:v for k,v in self.current.items() if k != "quoteAudit"})
        extra = saved["quoteAudit"]["observations"][-1]
        self.assertEqual(extra,dict(signalClose=self.target,forSignalClose=self.close,
                                    source=bot.TARGETED_EXIT,timely=True,**self.quote))
        self.assertEqual(saved["quoteAudit"]["samples"],1)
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
        self.restore.assert_not_called()
        self.publish.assert_not_called()

    def test_concurrent_exit_or_lost_entry_does_not_overwrite(self):
        self.current["quoteAudit"]["observations"].append(
            dict(signalClose=self.target,side=0,timely=True,**self.quote))
        self.assertEqual(follow.follow_up("o/r",self.entry,self.deadline),"timeout already sampled")
        self.current["quoteAudit"]["observations"].clear()
        self.assertEqual(follow.follow_up("o/r",self.entry,self.deadline),
                         "entry no longer matches the durable cohort")
        self.publish.assert_not_called()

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
