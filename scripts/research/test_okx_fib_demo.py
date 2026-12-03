import json
import unittest
from decimal import Decimal as D
from unittest.mock import Mock, patch

import okx_fib_demo as fib


class FibDemoTests(unittest.TestCase):
    def test_scan_delays_preserve_first_measurement_and_count_unseen_closes(self):
        interval = 900000
        self.assertEqual(fib.scan_delays({}, interval, interval, 2*interval+123), [123])
        prior = {"bar": interval, "firstScannedAt": 2*interval+67000}
        self.assertEqual(fib.scan_delays(prior, 4*interval, interval, 5*interval+350000),
                         [67000, None, None, 350000])
        prior["scanDelaysMs"] = [5000]*23 + [67000]
        self.assertEqual(fib.scan_delays(prior, 2*interval, interval, 3*interval+30),
                         [5000]*22 + [67000, 30])
        self.assertEqual(fib.scan_delays(prior, 100*interval, interval, 101*interval+10),
                         [None]*23 + [10])

    def test_mirrored_zone_reclaim_and_no_premature_entry(self):
        def bar(t, o, h, l, c):
            return (t, *map(D, (o,h,l,c)))
        bars=[bar(i,106,108,104,106) for i in range(24)]
        bars[1]=bar(1,104,109,100,106)
        bars[19]=bar(19,115,120,114,118)
        bars.extend([bar(24,110,111,108,109),bar(25,109,113,109,112)])
        self.assertEqual(fib.signal(bars,D(".1"))["side"],"buy")
        mirrored=[(t,220-o,220-l,220-h,220-c) for t,o,h,l,c in bars]
        self.assertEqual(fib.signal(mirrored,D(".1"))["side"],"sell")
        self.assertIsNone(fib.signal(bars[:-1]+[bar(25,109,113,108,109)],D(".1")))
        self.assertFalse(fib.worthwhile(D(119),D(108),D(120),1))

    def test_trend_filter_uses_twelve_finished_higher_bars(self):
        for frame, group in [("15m",4),("30m",4),("1H",4),("4H",6)]:
            dt=fib.FRAMES[frame]*60000
            bars=[(i*dt,0,0,0,D(i+1)) for i in range(12*group)]
            self.assertIsNone(fib.trend_filter_passes(bars[1:],frame,"buy"))
            self.assertTrue(fib.trend_filter_passes(bars,frame,"buy"))
            self.assertFalse(fib.trend_filter_passes(bars,frame,"sell"))
            bars.append((len(bars)*dt,0,0,0,D(0)))
            self.assertTrue(fib.trend_filter_passes(bars,frame,"buy"))
            flat=[(*b[:4],D(100)) for b in bars]
            for side in ("buy","sell"):
                self.assertFalse(fib.trend_filter_passes(flat,frame,side))

    def test_scan_gap_audits_only_skipped_closes_with_full_history(self):
        bars=[(i,100,102,98,100) for i in range(30)]
        seen=[]
        def detect(window,tick):
            self.assertEqual(len(window),26)
            seen.append(window[-1][0])
            return {"side":"buy" if window[-1][0]%2 else "sell"}
        with patch.object(fib,"signal",side_effect=detect):
            self.assertIsNone(fib.scan_gap(None,bars,1,D(1)))
            self.assertIsNone(fib.scan_gap(28,bars,1,D(1)))
            result=fib.scan_gap(22,bars,1,D(1))
        self.assertEqual(seen,[25,26,27,28])
        self.assertEqual(result,dict(previousBar=22,throughBar=28,missed=6,checked=4,unavailable=2,longs=2,shorts=2))

    def test_paper_stop_first_and_gap(self):
        t=dict(state="open",side="buy",entry="100",stop="95",target="110",next=10)
        fib.mark_paper(t,[(10,D(91),D(112),D(90),D(110))],10)
        self.assertEqual((t["state"],t["exit"]),("closed","91"))
        self.assertEqual((t["exitCandleAt"],t["exitReason"]),(10,"stop"))
        t.update(state="open",next=5)
        fib.mark_paper(t,[(10,1,1,1,1)],10)
        self.assertEqual(t["state"],"data_gap")

    def test_15m_buy_snapshot_bar_persists_paper_exit_evidence(self):
        bar=1796079600000
        interval=15*60000
        trade=dict(frame="15m",bar=bar,side="buy",state="open",entry="100",
                   stop="95",target="110",next=bar+interval)
        fib.mark_paper(trade,[(bar+interval,D(100),D(108),D(94),D(102))],interval)
        self.assertEqual((trade["state"],trade["exit"],trade["exitCandleAt"],trade["exitReason"]),
                         ("closed","95",bar+interval,"stop"))

    def test_break_even_is_paired_and_arms_only_after_a_confirming_close(self):
        for side, sign in [("buy", 1), ("sell", -1)]:
            def bar(t,o,h,l,c):
                prices = [D(100+sign*(x-100)) for x in (o,h,l,c)]
                return (t,prices[0],max(prices[1:3]),min(prices[1:3]),prices[3])
            variant = {"state":"open","armed":False}
            trade = dict(state="open", side=side,entry="100",stop=str(100-sign*5),
                         target=str(100+sign*15),next=10,breakEven1R=variant)
            fib.mark_paper(trade,[bar(10,100,108,98,104)],10)
            self.assertFalse(variant["armed"])
            fib.mark_paper(trade,[bar(20,104,110,99,105)],10)
            self.assertEqual(variant, {"state":"open","armed":True})
            fib.mark_paper(trade,[bar(30,106,109,99,108)],10)
            self.assertEqual(variant["exit"], "100")
            self.assertLess(D(variant["net"]), 0)  # fees still apply at entry price
            self.assertEqual(trade["state"], "open")
            fib.mark_paper(trade,[bar(40,117,118,90,110)],10)
            self.assertEqual(trade["exit"],trade["target"])  # known open before later stop
            self.assertEqual(variant["exit"], "100")

    def test_four_bar_losing_exit_uses_next_open_and_leaves_baseline_running(self):
        for side, sign in [("buy",1),("sell",-1)]:
            timed = {"state":"open"}
            trade = dict(state="open",side=side,entry="100",target=str(100+10*sign),
                         stop=str(100-5*sign),bar=0,next=1,fourBarExit=timed)
            candles = [(t,D(100),D(102),D(98),D(100-sign)) for t in range(1,5)]
            mark = lambda rows: fib.mark_paper(trade,rows,1)
            mark(candles)
            self.assertEqual(timed,{"state":"open","exitPending":True})
            mark(candles)
            mark([(5,D(100-2*sign),D(103),D(97),D(100))])
            self.assertTrue(timed["early"])
            self.assertEqual(D(timed["exit"]),D(100-2*sign))
            self.assertEqual((timed["exitCandleAt"],timed["exitReason"]),(5,"four_bar_loss"))
            self.assertEqual(trade["state"],"open")

    def test_reserve_before_post_and_reconcile_missing(self):
        journal=Mock()
        journal.data={"demo":[]}
        signal=dict(side="sell",frame="15m",bar=0,target="99",stop="101")
        quote = {"time": fib.QUARTER, "bid": "100", "ask": "100.1"}
        def ambiguous(*args):
            journal.save.assert_called_once()
            self.assertEqual(journal.data["demo"][0]["state"],"reserved")
            self.assertEqual(args[-1], quote["time"] + 5000)
            self.assertEqual(json.loads(args[-2])["px"], "100")
            order = journal.data["demo"][0]
            self.assertEqual((order["entryQuote"], order["limitPrice"], order["expiresAt"]),
                             (quote, "100", args[-1]))
            raise TimeoutError
        with (patch.object(fib.time,"time",return_value=(fib.QUARTER+1500)/1000),
              patch.object(fib,"request",side_effect=ambiguous), self.assertRaises(TimeoutError)):
            fib.execute((),journal,signal,quote)
        with patch.object(fib,"read_order",return_value=None):
            fib.reconcile((),journal.data["demo"][0])
        self.assertEqual(journal.data["demo"][0]["state"],"reserved")

    def test_slow_reservation_suppresses_post_and_releases_only_unsent_order(self):
        close = fib.QUARTER
        for quoted_at, checked, expires in [(close, close+5000, close+5000),
                                             (2*close-1000, 2*close, 2*close),
                                             (close-1, close+30, close+4999)]:
            with self.subTest(quoted_at=quoted_at):
                existing = {"id":"previous", "state":"closed"}
                trade = dict(side="buy",frame="15m",bar=0,target="105",stop="98")
                journal = Mock(data={"demo":[existing], "frames":{"15m":{}}})
                quote = {"time":quoted_at, "bid":"99", "ask":"100"}
                times = [max(quoted_at, close)/1000, checked/1000]
                with (patch.object(fib.time,"time",side_effect=times),
                      patch.object(fib,"request") as post):
                    fib.execute((),journal,trade,quote)
                post.assert_not_called()
                self.assertEqual(journal.data["demo"], [existing])
                self.assertEqual(journal.save.call_count, 2)
                self.assertEqual(trade["lastSkippedEntry"], {"checkedAt":checked, "entryQuote":quote,
                                                            "limitPrice":"100", "expiresAt":expires})

    def test_venue_deadline_rejection_records_terminal_signal_and_prevents_repost(self):
        quote = {"time":fib.QUARTER, "bid":"99", "ask":"100"}
        for code, state in [("50036","rejected"), ("50037","rejected"), ("50004","reserved")]:
            with self.subTest(code=code):
                trade = dict(side="buy",frame="15m",bar=0,target="105",stop="98",state="open")
                journal = Mock(data={"frames":{"15m":{"bar":0}}, "demo":[], "paper":[trade]})
                exc = fib.VenueError(200, "POST", fib.ORDER, {"code":code})
                with (patch.object(fib.time,"time",return_value=fib.QUARTER/1000),
                      patch.object(fib, "request",side_effect=exc) as post,
                      patch.object(fib,"FRAMES",{"15m":15}), patch.object(fib,"mark_paper"),
                      patch.object(fib,"candles",return_value=[(0,100,101,99,100)]),
                      patch.object(fib,"get",return_value=[{"tickSz":"0.1"}]),
                      patch.object(fib,"read_order",return_value=None)):
                    with self.assertRaises(fib.VenueError):
                        fib.execute((),journal,trade,quote)
                    fib.scan((),journal)
                    post.assert_called_once()
                order, = journal.data["demo"]
                self.assertEqual(order["state"], state)
                self.assertEqual(order.get("venueCode"), code if state=="rejected" else None)

    def test_late_entry_requires_fresh_confirmation_and_intact_levels(self):
        close = 4 * 3600000
        quarter = fib.QUARTER
        trade = dict(frame="4H", bar=0, side="buy", entry="100", stop="95", target="120")
        def row(t, o, h, l, c, confirmed):
            return [str(t),o,h,l,c,None,None,None,confirmed]
        rows = [row(close,"100","103","99","102","1"),
                row(close+quarter,"102","103","101","102","0")]
        def decision(data, price="102", delay=18):
            return fib.entry_decision(trade, data, D(price), close+delay*60000)
        self.assertEqual(decision(rows), "Einstieg freigegeben")
        self.assertIn("Bestätigung", decision(rows,"99"))
        self.assertIn("Gebühren", decision(rows,"118"))
        self.assertIn("abgelaufen", decision(rows,delay=30))
        self.assertIn("Kursdaten", decision(rows[1:]))
        rows[0][3] = "95"
        self.assertIn("berührt", decision(rows))
        trade.update(frame="15m",bar=close-quarter)
        self.assertIn("abgelaufen", decision(rows))

    def test_recheck_existing_paper_signal_once_even_after_restart(self):
        from contextlib import ExitStack
        close = fib.QUARTER
        paper = dict(frame="15m", bar=0, side="buy", entry="100", stop="95",
                     target="120", state="open", next=close)
        journal = Mock()
        journal.data = dict(frames={"15m": {"bar": 0,"signal": "buy"}}, paper=[paper], demo=[])
        rows = [[close,"100","103","99","102",0,0,0,"0"]]
        def venue(path,*args,**kwargs):
            if path.endswith("/instruments"):
                return [{"tickSz":"0.1"}]
            return rows if path.endswith("/candles") else []
        def submit(keys, journal, trade, price):
            journal.data["demo"].append(dict(frame="15m",bar=0,state="unfilled"))
        with ExitStack() as mocks:
            for name, value in dict(FRAMES={"15m":15}, NAMES=()).items():
                mocks.enter_context(patch.object(fib,name,value))
            for name, value in dict(Journal=journal,candles=[(0,100,101,99,100)],
                                    check=None,quote=({"ts": str(close+3*60000)},D(101),D(102))).items():
                mocks.enter_context(patch.object(fib,name,return_value=value))
            mocks.enter_context(patch.object(fib.time,"time",return_value=close/1000+3*60))
            mocks.enter_context(patch.object(fib,"get",side_effect=venue))
            execute=mocks.enter_context(patch.object(fib,"execute",side_effect=submit))
            fib.main()
            fib.main()
            execute.assert_called_once()
            self.assertEqual(paper["firstEntryQuote"], {"time":close+3*60000,"bid":"101","ask":"102"})
            self.assertEqual(len(journal.data["paper"]),1)

    def test_retired_frames_mark_paper_and_reconcile_without_creating_entries(self):
        for frame in ("30m", "1H", "4H"):
            with self.subTest(frame=frame):
                minutes = fib.FRAMES[frame]
                bars = [(i*minutes*60000, D(100), D(102), D(98), D(101)) for i in range(24)]
                paper = dict(frame=frame, side="buy", entry="100", stop="99", target="103",
                             bar=bars[-2][0], next=bars[-1][0], state="open")
                receipt = dict(frame=frame, bar=0, state="reserved")
                journal = Mock(data=dict(frames={}, paper=[paper], demo=[receipt]))
                with (patch.object(fib, "FRAMES", {frame: minutes}), patch.object(fib,"candles",return_value=bars),
                      patch.object(fib,"signal",return_value=dict(side="buy",entry="100",stop="99",target="103")),
                      patch.object(fib,"get",return_value=[{"tickSz":"0.1"}]) as get,
                      patch.object(fib,"reconcile") as reconcile, patch.object(fib,"request") as post):
                    fib.scan((), journal)
                    self.assertEqual(paper["state"], "closed")
                    self.assertEqual(journal.data["paper"], [paper])
                    self.assertEqual(journal.data["frames"][frame]["decision"], fib.ARCHIVED)
                    reconcile.assert_called_once_with((), receipt)
                    with self.assertRaises(ValueError):
                        fib.execute((), journal, paper, D(100))
                    post.assert_not_called()
                    get.assert_called_once()


class JournalTraceTests(unittest.TestCase):
    def test_legacy_signal_history_survives_new_bar_and_retries(self):
        trade = {"frame": "4H", "bar": 100}
        data = {"paper": [trade], "frames": {"4H": {"bar": 100, "decision": "Einstiegsfenster abgelaufen"}}}
        fib.retain_decisions(data, 200)
        fib.retain_decisions(data, 201)
        data["frames"]["4H"] = {"bar": 300, "decision": "Andere Kerze"}
        fib.retain_decisions(data, 400)
        self.assertEqual(trade["decisions"], [{"reportedAt": 200, "reason": "Einstiegsfenster abgelaufen"}])

    def test_missing_fill_timestamp_stays_unknown(self):
        for value in (None, "", "0", "NaN", "-1"):
            self.assertIsNone(fib.fill_time({"fillTime": value}))
        self.assertEqual(fib.fill_time({"fillTime": "1795886382162"}), 1795886382162)

    def test_closed_demo_records_venue_receipts_and_fees(self):
        trade = dict(id="demo1", side="buy", state="reserved")
        entry = dict(ordId="entry1",state="filled", accFillSz=str(fib.SIZE), feeCcy="USDC", avgPx="100", fee="-0.01", fillTime="1000")
        protection = dict(instId=fib.INSTRUMENT, algoClOrdId="demo1P", state="effective", ordIdList=["exit1"],
                          tpTriggerPx="110",tpTriggerPxType="last",slTriggerPx="95",
                          slTriggerPxType="mark",triggerTime="1900",actualPx="109.9")
        exit_fill = dict(ordId="exit1",state="filled", instId=fib.INSTRUMENT, side="sell", accFillSz=str(fib.SIZE),
                         feeCcy="USDC", avgPx="110", pnl="1", fee="-0.02", fillTime="2000")
        with patch.object(fib,"read_order",return_value=entry), patch.object(fib,"get",side_effect=[[protection],[exit_fill]]):
            fib.reconcile((),trade)
        self.assertEqual((trade["state"],trade["entryFillAt"],trade["exitFillAt"],trade["afterFees"]),
                         ("closed",1000,2000,"0.97"))
        self.assertEqual(trade["okxExitTrigger"],{
            "algoClOrdId":"demo1P","state":"effective","triggerTime":"1900","actualPx":"109.9",
        })
        self.assertEqual(trade["okxExitConfig"],{
            "tpTriggerPx":"110","tpTriggerPxType":"last","slTriggerPx":"95","slTriggerPxType":"mark"
        })
        self.assertEqual(trade["okxExitFill"],{"ordId":"exit1","avgPx":"110","fillTime":2000})

        self.assertEqual((trade["entryOrder"], trade["exitOrder"]), ("entry1","exit1"))
        journal = Mock()
        journal.data = {"demo":[trade]}
        with patch.object(fib,"funding_between_orders",side_effect=[None,D("-0.03")]) as bills:
            fib.reconcile_closed_funding((),journal)
            self.assertNotIn("demoNetUSDC",trade)
            fib.reconcile_closed_funding((),journal)
            fib.reconcile_closed_funding((),journal)
            self.assertEqual(bills.call_count,2)
            self.assertEqual(trade["demoNetUSDC"],"0.94")
            journal.save.assert_called_once()

    def test_restart_readback_preserves_trigger_through_sparse_and_linked_fill(self):
        trade = dict(id="demo1", side="buy", state="reserved")
        entry = dict(ordId="entry", state="filled", accFillSz=str(fib.SIZE),
                     feeCcy="USDC", fee="-0.01", avgPx="100")
        algo = dict(instId=fib.INSTRUMENT, algoId="algo1", algoClOrdId="demo1P", state="effective",
                    ordIdList=["exit1"], actualSide="sl", triggerTime="1500",
                    actualPx="58774", slTriggerPx="95", slTriggerPxType="mark")
        partial = dict(state="partially_filled")
        missing = fib.VenueError(200, "GET", "/order-algo", {"code":"51603","data":[]})
        linked = dict(instId=fib.INSTRUMENT, algoId="algo1", state="filled",
                      algoClOrdId="demo1P", ordId="exit1")
        fill = dict(ordId="exit1", state="filled", instId=fib.INSTRUMENT, side="sell",
                    accFillSz=str(fib.SIZE), feeCcy="USDC", avgPx="94", pnl="-0.02", fee="-0.01")
        replies = [[algo], [partial], [dict(algo, actualSide="", slTriggerPx=" ")], [partial],
                   missing, [], [], [linked], [fill]]
        with patch.object(fib, "read_order", return_value=entry), patch.object(fib, "get", side_effect=replies):
            fib.reconcile((), trade)
            self.assertEqual(trade["state"], "filled")
            trade = json.loads(json.dumps(trade))
            fib.reconcile((), trade)
            self.assertEqual(trade["okxExitConfig"]["slTriggerPx"], "95")
            self.assertEqual(trade["okxExitTrigger"]["actualSide"], "sl")
            self.assertEqual(trade["okxExitTrigger"]["actualPx"], "58774")
            trade = json.loads(json.dumps(trade))
            fib.reconcile((), trade)
        self.assertEqual(trade["state"], "closed")
        self.assertEqual(trade["okxExitTrigger"]["actualSide"], "sl")
        self.assertEqual(trade["okxExitTrigger"]["triggerTime"], "1500")
        self.assertEqual(trade["okxExitTrigger"]["actualPx"], "58774")
        self.assertEqual(trade["okxExitFill"]["avgPx"], "94")

    def test_linked_fill_conflicting_algo_id_clears_trigger_attribution(self):
        trade = dict(id="demo1", side="buy", state="filled",
                     okxExitTrigger={"algoId":"algo1","algoClOrdId":"demo1P","state":"effective",
                                     "actualSide":"sl","triggerTime":"1500","actualPx":"58774"})
        entry = dict(ordId="entry", state="filled", accFillSz=str(fib.SIZE),
                     feeCcy="USDC", fee="-0.01", avgPx="100")
        missing = fib.VenueError(200, "GET", "/order-algo", {"code":"51603","data":[]})
        linked = dict(instId=fib.INSTRUMENT, algoId="algo2", state="filled",
                      algoClOrdId="demo1P", ordId="exit1")
        fill = dict(ordId="exit1", state="filled", instId=fib.INSTRUMENT, side="sell",
                    accFillSz=str(fib.SIZE), feeCcy="USDC", avgPx="58774",
                    pnl="-0.02", fee="-0.01")
        replies = [[], [], [linked], [fill]]
        with patch.object(fib, "read_order", return_value=entry), patch.object(
                fib, "get", side_effect=[missing, *replies]):
            trade = json.loads(json.dumps(trade))
            fib.reconcile((), trade)

        self.assertEqual((trade["state"], trade["exit"]), ("closed", "58774"))
        self.assertNotIn("okxExitTrigger", trade)
        self.assertEqual(trade["okxExitFill"]["avgPx"], "58774")

    def test_conflicting_algo_identity_does_not_merge_trigger_evidence(self):
        trade = dict(id="demo1", side="buy", state="reserved")
        entry = dict(ordId="entry", state="filled", accFillSz=str(fib.SIZE),
                     feeCcy="USDC", fee="-0.01", avgPx="100")
        first = dict(instId=fib.INSTRUMENT, algoId="algo1", algoClOrdId="demo1P",
                     state="effective", ordIdList=["exit1"], actualSide="sl",
                     triggerTime="1500", actualPx="95")
        conflicting = dict(instId=fib.INSTRUMENT, algoId="algo2", algoClOrdId="demo1P",
                           state="effective", ordIdList=["exit1"], actualSide="tp",
                           triggerTime="2000")
        partial = dict(state="partially_filled")
        replies = [[first], [partial], [conflicting], [partial]]
        with patch.object(fib, "read_order", return_value=entry), patch.object(fib, "get", side_effect=replies):
            fib.reconcile((), trade)
            trade = json.loads(json.dumps(trade))
            fib.reconcile((), trade)

        self.assertEqual(trade["okxExitTrigger"], {
            "algoId":"algo2", "algoClOrdId":"demo1P", "state":"effective",
            "actualSide":"tp", "triggerTime":"2000"
        })

    def test_two_poll_linked_fill_keeps_config_but_not_stale_trigger_evidence(self):
        trade = dict(id="demo1", frame="30m", bar=1796090400000, side="buy", state="reserved",
                     okxExitTrigger={"state":"live","tpTriggerPx":"60000","tpTriggerPxType":"last",
                                     "slTriggerPx":"58000","slTriggerPxType":"mark"})
        entry = dict(ordId="entry1",state="filled",accFillSz=str(fib.SIZE),feeCcy="USDC",
                     avgPx="59000",fee="-0.01",fillTime="1000")
        live = dict(instId=fib.INSTRUMENT,algoClOrdId="demo1P",state="live",
                    tpTriggerPx="60000",tpTriggerPxType="last",
                    slTriggerPx="58000",slTriggerPxType="mark")
        linked = dict(instId=fib.INSTRUMENT,state="filled",algoClOrdId="demo1P",ordId="exit1")
        exit_fill = dict(ordId="exit1",state="filled",instId=fib.INSTRUMENT,side="sell",
                         accFillSz=str(fib.SIZE),feeCcy="USDC",avgPx="58774",
                         pnl="-0.02",fee="-0.01")
        polls = 0

        def venue(path, *args, **kwargs):
            nonlocal polls
            if path.endswith("/order-algo"):
                polls += 1
                if polls == 1:
                    return [live]
                raise fib.VenueError(200,"GET",path,{"code":"51603","data":[]})
            if path.endswith("/positions"):
                return []
            if path.endswith("/orders-algo-history"):
                return []
            if path.endswith("/orders-history"):
                return [linked]
            if path == fib.ORDER:
                return [exit_fill]
            if path.endswith("/ticker"):
                return [dict(instId=fib.INSTRUMENT,last="58774",ts="2000")]
            self.fail("unexpected venue request: "+path)

        with patch.object(fib,"read_order",return_value=entry), patch.object(fib,"get",side_effect=venue):
            fib.reconcile((),trade)
            self.assertEqual(trade["state"],"filled")
            self.assertNotIn("okxExitTrigger",trade)
            self.assertEqual(trade["okxExitConfig"],{
                "tpTriggerPx":"60000","tpTriggerPxType":"last",
                "slTriggerPx":"58000","slTriggerPxType":"mark"
            })
            fib.reconcile((),trade)

        self.assertEqual((trade["state"],trade["exit"],trade["exitOrder"]),("closed","58774","exit1"))
        self.assertEqual(trade["protection"],"effective")
        self.assertEqual(trade["okxExitFill"],{"ordId":"exit1","avgPx":"58774","fillTime":None})
        self.assertNotIn("okxExitTrigger",trade)
        self.assertEqual(trade["okxExitConfig"]["slTriggerPx"],"58000")
        self.assertNotIn("exitFillAt",trade)

    def test_zero_funding_and_missing_legacy_receipts(self):
        complete=dict(state="closed",entryOrder="1",exitOrder="2",reservedAt=123,afterFees="1.25")
        legacy=dict(state="closed",afterFees="2")
        journal=Mock()
        journal.data={"demo":[legacy,complete]}
        with patch.object(fib,"funding_between_orders",return_value=D("0")) as bills:
            fib.reconcile_closed_funding((),journal)
            bills.assert_called_once()
        self.assertNotIn("demoNetUSDC",legacy)
        self.assertEqual(complete["demoNetUSDC"],"1.25")
