import json
from copy import deepcopy
from unittest import TestCase
from unittest.mock import patch
import btc_scalp_paper as bot


class CoverageTest(TestCase):
    def test_legacy_state_timing_boundary_and_retry(self):
        m=bot.M
        old=dict(start=21*m,cursor=25*m,balance=1000.,closed=0,trades=[],nextEntry=0,minutes=4)
        bars={t*m:(100,101,99,100,1) for t in range(35)}
        bars[25*m]=(100,103,99,102,3)
        with patch.object(bot,"candles",return_value=bars),patch.object(bot.time,"time",return_value=30*m/1000):
            state=bot.report(old,30*m)
            stats=state["coverage"]
            self.assertEqual((stats["unclassified"],stats["timely"],stats["delayed"]),(4,2,3))
            self.assertEqual((stats["signals"],stats["entries"]),(1,1))
            before=deepcopy(state)
            self.assertEqual(bot.report(state,30*m),before)

    def test_quote_comparison_requires_same_minute_side_and_entry(self):
        for side in (1,-1):
            stamp=100*bot.M
            entry=100*(1+side*bot.IMPACT)
            sample=dict(signalClose=stamp,side=side,timely=True,entryQuote=entry*(1+side*.0003))
            state=dict(quoteAudit=dict(signals=[sample]),nextEntry=stamp)
            bar=(100,100.01,99.99,100,10)
            bot.step(state,stamp,bar,-side)
            self.assertNotIn("matchedEntries",state["quoteAudit"])
            state.pop("position")
            bot.step(state,stamp,bar,side)
            bot.step(state,stamp+bot.M,bar,side)
            self.assertEqual(state["quoteAudit"]["matchedEntries"],1)
            self.assertAlmostEqual(sample["adverseBps"],3)

    def test_stop_candle_extreme_has_uncertain_order(self):
        for side in (1,-1):
            trade=dict(at=0,exitBar=0,entry=100,side=side,pnl=-.55,reason="stop")
            peak=bot.peak_pnl(trade,{0:(100,101,99,100,1)})
            self.assertLess(peak["netLower"],0)
            self.assertGreater(peak["netUpper"],0)
            trade.update(reason="timeout",pnl=-.2)
            peak=bot.peak_pnl(trade,{0:(100,100.34,99.66,100,1)})
            self.assertGreater(peak["netLower"],0)
            self.assertEqual(peak["netUpper"],peak["netLower"])

    def test_outcomes_follow_entry_timing_across_saved_runs(self):
        state=dict(balance=1000.,closed=0,trades=[],nextEntry=0)
        flat=(100,100,100,100,1)
        rally=(100,102,100,101,1)
        for start,timing in [(0,"timely"),(10,"delayed"),(20,"timely")]:
            bot.step(state,start*bot.M,flat,1,entry_timing=timing)
            state=json.loads(json.dumps(state))
            bot.step(state,(start+1)*bot.M,rally,0,entry_timing="delayed")
        results=state["entryTimingResults"]
        self.assertEqual(results["timely"]["closed"],2)
        self.assertEqual(results["delayed"]["closed"],1)
        for timing in results:
            expected=sum(t["pnl"] for t in state["trades"] if t["entryTiming"]==timing)
            self.assertAlmostEqual(results[timing]["pnl"],expected)
        self.assertAlmostEqual(sum(g["pnl"] for g in results.values()),state["balance"]-1000.)

    def test_preexisting_position_has_unknown_entry_timing(self):
        state=dict(balance=999.,closed=1,trades=[],nextEntry=0,
                   position=dict(at=0,entry=100,side=1))
        bot.step(state,bot.M,(100,102,100,101,1),0,entry_timing="timely")
        self.assertEqual(set(state["entryTimingResults"]),{"unknown"})
        group=state["entryTimingResults"]["unknown"]
        self.assertEqual(group["closed"],1)
        self.assertAlmostEqual(group["pnl"],state["balance"]-999.)
