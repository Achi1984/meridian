import json
from copy import deepcopy
from unittest import TestCase
from unittest.mock import patch

import btc_scalp_paper as bot


class ActivityFilterTest(TestCase):
    base = 1_800_000_000_000 // bot.M * bot.M

    def at(self, minute):
        return self.base + minute*bot.M

    def setUp(self):
        self.bars = {self.at(i): (100,100,100,100,1) for i in range(-60,150)}
        self.market = patch.object(bot, "candles", return_value=self.bars).start()
        self.addCleanup(patch.stopall)

    def update(self, state, minute):
        now = self.at(minute)
        with patch.object(bot.time, "time", return_value=now/1000):
            return bot.report(state, now)

    def legacy(self, cursor=0):
        return dict(start=self.at(-20), cursor=self.at(cursor), nextEntry=self.at(-20),
                    balance=1000., closed=0, trades=[], minutes=20+cursor)

    def test_inclusive_cost_hurdle_and_lookback_excludes_oldest(self):
        study = bot.new_activity_comparison(self.base)
        flat = (10000,10000,10000,10000,1)
        bars = [(9990,40000,10,12000,1)] + [flat]*19 + [(10000,10026,10000,10000,1)]
        saved = bot.activity_decision(study, bars, self.base)
        self.assertAlmostEqual(saved["rangeFraction"], .0026)
        self.assertEqual((saved["high"],saved["low"],saved["cohort"]), (10026,10000,"qualifying"))
        bars[-1] = (10000,10025,10000,10000,1)
        self.assertEqual(bot.activity_decision(study,bars,self.base)["cohort"],"skipped")

    def test_first_run_backlog_and_legacy_open_are_outside_study(self):
        self.bars[self.at(-4)] = (100,101,100,101,4)
        self.bars[self.at(-3)] = (101,103,101,102,1)
        state = self.update(self.legacy(-10),0)
        self.assertEqual(state["closed"],1)
        study = state["activityFilterComparison"]
        self.assertEqual((study["start"],study["delayedEntriesExcluded"],study["paired"]["closed"]),
                         (self.at(1),0,0))
        state = self.legacy()
        state["position"] = dict(at=self.at(-1),entry=100,side=1,entryTiming="timely")
        self.bars[self.at(0)] = (100,104,100,104,1)
        self.update(state,1)
        self.assertEqual(state["closed"],1)
        self.assertEqual(state["activityFilterComparison"]["paired"]["closed"],0)
        self.assertNotIn("activityFilterDecision",state["trades"][0])

    def test_paired_results_use_entry_snapshot_and_survive_restarts(self):
        self.bars[self.at(0)] = (100,100.10,100,100.10,4)  # Long, below hurdle
        self.bars[self.at(1)] = (100.10,100.15,100.10,100.12,1)
        self.bars[self.at(2)] = (100.10,100.10,99,99,1)  # stop at later observation
        self.bars[self.at(30)] = (100,100,99.50,99.50,4)  # Short, above hurdle
        self.bars[self.at(31)] = (99.5,99.5,97,97.5,1)  # same-bar target
        initial = self.update(self.legacy(),0)
        state = self.update(initial,2)
        decision = state["position"]["activityFilterDecision"]
        self.assertEqual((decision["cohort"],decision["high"],decision["low"],decision["lastClose"]),
                         ("skipped",100.10,100,100.10))
        self.assertEqual(decision["observedAt"],self.at(2))
        self.assertEqual(state["activityFilterComparison"]["paired"]["closed"],0)
        self.assertEqual(state["activityFilterComparison"]["skipped"]["entries"],1)
        state = self.update(json.loads(json.dumps(state)),4)
        state = self.update(state,32)
        study = state["activityFilterComparison"]
        loss, gain = [t["pnl"] for t in state["trades"]]
        self.assertLess(loss,0)
        self.assertGreater(gain,0)
        self.assertEqual((study["qualifying"]["entries"],study["skipped"]["entries"]),(1,1))
        self.assertEqual((study["qualifying"]["closed"],study["skipped"]["closed"]),(1,1))
        self.assertEqual(study["paired"],dict(closed=2,baselineNetUSDT=loss+gain,
                                               filteredNetUSDT=gain,differenceUSDT=-loss))
        self.assertEqual(decision,state["trades"][0]["activityFilterDecision"])
        self.assertEqual(state["trades"][1]["activityFilterDecision"]["cohort"],"qualifying")
        self.assertEqual(self.update(json.loads(json.dumps(state)),32),state)
        self.assertFalse(any("activityFilterDecision" in trade for arm in
                             state["timeoutComparison"]["arms"].values() for trade in arm["trades"]))

    def test_delayed_and_blocked_entries_are_never_admitted(self):
        self.bars[self.at(0)] = (100,101,100,101,4)
        self.bars[self.at(1)] = (101,103,101,102,5)  # first entry and immediate target
        self.bars[self.at(2)] = (102,104,102,103,6)  # new signal, on cooldown
        state = self.update(self.legacy(),0)
        state = self.update(state,10)
        study = state["activityFilterComparison"]
        self.assertEqual((study["delayedEntriesExcluded"],study["paired"]["closed"]),(1,0))
        self.assertEqual((state["closed"],state["coverage"]["entries"]),(1,1))
        self.assertGreater(state["coverage"]["blockedCooldown"],0)
        before = deepcopy(study)
        self.update(state,10)
        self.assertEqual(study,before)
