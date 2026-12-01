from copy import deepcopy
import json
import sys
from types import SimpleNamespace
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

    def test_round_trip_comparison_uses_side_correct_quotes_and_fixed_notional(self):
        minute=bot.M
        trades=[
            dict(at=0,side=1,entry=100,exitBar=5*minute,exit=101,pnl=.4,reason="timeout"),
            dict(at=20*minute,side=-1,entry=100,exitBar=25*minute,exit=99,pnl=-.2,reason="timeout"),
        ]
        def sample(close,side,bid,ask):
            return dict(signalClose=close,side=side,timely=True,
                        observedAt=close+750,bid=bid,ask=ask)
        state=dict(trades=trades,quoteAudit=dict(prospectiveStart=0,observations=[
            sample(0,1,99,101),
            sample(6*minute,0,102,103),
            sample(20*minute,-1,99,100),
            sample(26*minute,0,97,98),
        ]))

        result=bot.quote_round_trip_comparison(state)

        self.assertEqual(result["status"],"hypothetical_only")
        self.assertEqual(result["observedExecutions"],0)
        self.assertEqual((result["eligibleClosedTrades"],result["paired"]),(2,2))
        self.assertEqual((result["missingEntry"],result["missingExit"]),(0,0))
        self.assertAlmostEqual(result["modeledNetUSDT"],.2)
        self.assertAlmostEqual(result["quoteBasedNetUSDT"],1.68)
        self.assertAlmostEqual(result["differenceUSDT"],1.48)

    def test_round_trip_comparison_excludes_late_missing_and_same_minute_exit_quotes(self):
        minute=bot.M
        trade=dict(at=0,side=1,entry=100,exitBar=minute,exit=101,pnl=.4,reason="timeout")
        def sample(close,observed_at,side=0,timely=True):
            return dict(signalClose=close,side=side,timely=timely,
                        observedAt=observed_at,bid=100,ask=101)
        state=dict(trades=[trade],quoteAudit=dict(prospectiveStart=0,observations=[
            sample(0,10_001,side=1,timely=False),
            sample(minute,minute+750),
            sample(2*minute,2*minute+10_001,timely=False),
        ]))

        result=bot.quote_round_trip_comparison(state)

        self.assertEqual(result["eligibleClosedTrades"],1)
        self.assertEqual((result["missingEntry"],result["missingExit"],result["paired"]),(1,1,0))
        self.assertIsNone(result["quoteBasedNetUSDT"])
        self.assertIsNone(result["differenceUSDT"])

        state["quoteAudit"]["observations"]=[
            sample(0,750,side=1),
            sample(minute,minute+750),
            sample(2*minute,2*minute),
        ]
        result=bot.quote_round_trip_comparison(state)
        self.assertEqual((result["missingExit"],result["paired"]),(1,0))
        state["quoteAudit"]["observations"][-1]=sample(2*minute,2*minute+1)
        result=bot.quote_round_trip_comparison(state)
        self.assertEqual((result["missingExit"],result["paired"]),(0,1))

    def test_round_trip_comparison_resumes_from_serialized_quote_observations(self):
        minute=bot.M
        trade=dict(at=0,side=-1,entry=100,exitBar=minute,exit=99,pnl=.3,reason="timeout")
        entry=dict(signalClose=0,side=-1,timely=True,observedAt=500,bid=99,ask=100)
        exit_quote=dict(signalClose=2*minute,side=0,timely=True,
                        observedAt=2*minute+1,bid=98,ask=99)
        state=dict(trades=[trade],quoteAudit=dict(prospectiveStart=0,observations=[entry]))
        partial=bot.quote_round_trip_comparison(state)
        self.assertEqual((partial["missingExit"],partial["paired"]),(1,0))

        restored=json.loads(json.dumps(state))
        restored["quoteAudit"]["observations"].append(exit_quote)
        result=bot.quote_round_trip_comparison(restored)
        self.assertEqual((result["eligibleClosedTrades"],result["paired"]),(1,1))
        self.assertEqual(result["observedExecutions"],0)
        self.assertEqual(bot.quote_round_trip_comparison(restored),result)
        restored["trades"].append(dict(trade))
        duplicate=bot.quote_round_trip_comparison(restored)
        self.assertEqual((duplicate["eligibleClosedTrades"],duplicate["paired"]),(0,0))
        self.assertEqual(duplicate["ambiguousClosedTrades"],2)

    def test_observe_quote_retains_timely_zero_signal_minutes_across_restart(self):
        minute=bot.M
        close=120*minute
        clock=[close-500]
        bars={t:(100,101,99,100,1) for t in range(close-21*minute,close,minute)}
        book=lambda symbol,minimum:dict(at=close+700,observedAt=close+800,bid=99,ask=101)
        sleep=lambda seconds:clock.__setitem__(0,clock[0]+int(seconds*1000))
        state={}
        with patch.dict(sys.modules,{"short_radar":SimpleNamespace(book=book)}), \
             patch.object(bot,"candles",return_value=bars), \
             patch.object(bot.time,"time",side_effect=lambda:clock[0]/1000), \
             patch.object(bot.time,"sleep",side_effect=sleep):
            bot.observe_quote(state)

        audit=state["quoteAudit"]
        self.assertEqual(len(audit["observations"]),1)
        self.assertEqual(audit["observations"][0]["signalClose"],close)
        self.assertEqual(audit["observations"][0]["side"],0)
        self.assertEqual(audit["observations"][0]["observedAt"],close+800)
        restored=json.loads(json.dumps(state))
        self.assertEqual(restored["quoteAudit"]["observations"],audit["observations"])

    def test_report_then_observe_initializes_fresh_audit_before_successful_quote(self):
        minute=bot.M
        now=120*minute+500
        close=now//minute*minute
        clock=[now]
        bars={t:(100,101,99,100,1) for t in range(close-21*minute,close,minute)}
        book=lambda symbol,minimum:dict(at=close+700,observedAt=close+800,bid=99,ask=101)
        sleep=lambda seconds:clock.__setitem__(0,clock[0]+int(seconds*1000))
        state=bot.report({},now)

        with patch.dict(sys.modules,{"short_radar":SimpleNamespace(book=book)}), \
             patch.object(bot,"candles",return_value=bars), \
             patch.object(bot.time,"time",side_effect=lambda:clock[0]/1000), \
             patch.object(bot.time,"sleep",side_effect=sleep):
            bot.observe_quote(state)

        audit=state["quoteAudit"]
        self.assertEqual((audit["samples"],audit["timely"],audit["signalsWithQuote"],audit["errors"]),
                         (1,1,0,0))
        self.assertEqual(len(audit["observations"]),1)
        self.assertEqual(audit["prospectiveStart"],now)

    def test_report_then_observe_preserves_partial_audit_and_counts_quote_error(self):
        minute=bot.M
        now=120*minute+500
        close=now//minute*minute
        clock=[now]
        bars={t:(100,101,99,100,1) for t in range(close-21*minute,close,minute)}
        prior_signal=dict(signalClose=close-minute,side=1,timely=True,
                          observedAt=close-minute+750,bid=99,ask=100)
        prior_observation=dict(signalClose=close-minute,side=0,timely=True,
                               observedAt=close-minute+750,bid=99,ask=100)
        existing_last=dict(signalClose=close-minute,side=0,timely=True,
                           observedAt=close-minute+750,bid=99,ask=100)
        audit=dict(samples=7,timely=5,signals=[prior_signal],
                   observations=[prior_observation],last=existing_last,
                   prospectiveStart=now-minute)
        old=dict(start=close+minute,cursor=close,balance=1000.,closed=0,trades=[],
                 nextEntry=close+minute,minutes=0,quoteAudit=audit)
        state=bot.report(old,now)
        sleep=lambda seconds:clock.__setitem__(0,clock[0]+int(seconds*1000))

        def fail_book(symbol,minimum):
            raise ValueError("quote unavailable")

        with patch.dict(sys.modules,{"short_radar":SimpleNamespace(book=fail_book)}), \
             patch.object(bot,"candles",return_value=bars), \
             patch.object(bot.time,"time",side_effect=lambda:clock[0]/1000), \
             patch.object(bot.time,"sleep",side_effect=sleep):
            bot.observe_quote(state)

        saved=state["quoteAudit"]
        self.assertEqual((saved["samples"],saved["timely"],saved["signalsWithQuote"],saved["errors"]),
                         (7,5,0,1))
        self.assertEqual(saved["signals"],[prior_signal])
        self.assertEqual(saved["observations"],[prior_observation])
        self.assertEqual(saved["last"],existing_last)
        self.assertEqual(saved["prospectiveStart"],now-minute)
        self.assertEqual(saved["lastError"],dict(signalClose=close,reason="ValueError"))

    def test_legacy_report_migration_admits_only_future_trades_and_survives_restart(self):
        minute=bot.M
        now=900_000_123
        legacy_trade=dict(at=minute,side=1,entry=100,exitBar=10*minute,
                          exit=101,pnl=.4,reason="timeout")
        def sample(close,side):
            return dict(signalClose=close,side=side,timely=True,
                        observedAt=close+750,bid=100,ask=101)
        state=dict(
            start=900_000_000,cursor=900_000_000,balance=1000.,closed=1,
            trades=[legacy_trade],nextEntry=900_000_000,minutes=0,
            quoteAudit=dict(signals=[sample(minute,1),sample(11*minute,-1)]),
        )

        migrated=bot.report(state,now)
        audit=migrated["quoteAudit"]
        result=audit["roundTripComparison"]
        self.assertEqual(audit["prospectiveStart"],now)
        self.assertEqual(result["coverageMode"],"opportunistic_observation_cadence")
        self.assertEqual((result["eligibleClosedTrades"],result["paired"]),(0,0))
        self.assertIsNone(result["modeledNetUSDT"])
        self.assertIsNone(result["quoteBasedNetUSDT"])

        entry_at=900_060_000
        trade=dict(at=entry_at,side=-1,entry=100,exitBar=entry_at+9*minute,
                   exit=99,pnl=.3,reason="timeout")
        audit["observations"]=[
            sample(entry_at,-1),sample(entry_at+10*minute,0)
        ]
        migrated["trades"].append(trade)
        restarted=bot.report(json.loads(json.dumps(migrated)),now)
        self.assertEqual(restarted["quoteAudit"]["prospectiveStart"],now)
        self.assertEqual((restarted["quoteAudit"]["roundTripComparison"]["eligibleClosedTrades"],
                          restarted["quoteAudit"]["roundTripComparison"]["paired"]),(1,1))

    def test_round_trip_comparison_rolls_with_retained_trade_window(self):
        minute=bot.M
        trades=[]
        observations=[]
        for index in range(101):
            at=(index+1)*minute
            trade=dict(at=at,side=1,entry=100,exitBar=at+9*minute,
                       exit=101,pnl=.1,reason="timeout")
            trades.append(trade)
            observations.extend([
                dict(signalClose=at,side=1,timely=True,observedAt=at+750,bid=99,ask=100),
                dict(signalClose=at+10*minute,side=0,timely=True,
                     observedAt=at+10*minute+750,bid=101,ask=102),
            ])
        state=dict(trades=trades[-100:],quoteAudit=dict(prospectiveStart=0,observations=observations))

        result=bot.quote_round_trip_comparison(state)

        self.assertEqual((result["eligibleClosedTrades"],result["paired"]),(100,100))
        self.assertEqual(result["retainedTradeLimit"],100)
        self.assertEqual(result["coverageMode"],"opportunistic_observation_cadence")
