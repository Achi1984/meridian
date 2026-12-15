import unittest

from pump_reversal import BAR, advance


class ReversalTest(unittest.TestCase):
    def test_first_break_then_retest(self):
        base = [(98, 100, 96, 99, 200)] * 20
        event = dict(start=BAR, cursor=BAR)
        def scan(n, bar, bid):
            quote = dict(at=n*BAR+50, observedAt=n*BAR+55, bid=bid, ask=bid+.1,
                         bidQty=100, askQty=100)
            advance(event, base+[bar], n*BAR, quote)
        scan(2, (101, 102, 97, 99, 500), 99)
        self.assertNotIn("direct", event)
        scan(3, (98, 99, 94, 95, 500), 95)
        self.assertEqual(event["direct"]["stop"], 102)
        scan(4, (96, 97, 94, 95, 220), 95)
        self.assertEqual(event["retest"]["stop"], 97)
        scan(5, (96, 104, 95, 103, 450), 103)
        for arm in ("direct","retest"):
            self.assertEqual(event[arm]["reason"], "stop")
            self.assertLess(event[arm]["beforeFunding"], 0)

    def test_gap_and_missing_book(self):
        bars = [(98,100,96,99,200)]*20+[(98,99,93,94,500)]
        event = dict(start=BAR,cursor=BAR,failedHigh=dict(stop=102,level=96))
        advance(event,bars,3*BAR,None)
        self.assertNotIn("direct",event)
        event["failedHigh"] = dict(stop=102,level=96)
        advance(event,bars,4*BAR,None)
        self.assertEqual(event["direct"]["status"],"noQuote")


    def test_archived_reversal_closes_open_leg_without_opening_pending_retest(self):
        bars = [(98,100,96,99,200)]*20 + [(99,100,94,95,500)]
        quote = dict(observedAt=3*BAR+50, bid=94.8, ask=94.9, bidQty=100, askQty=100)
        event = dict(start=BAR, cursor=2*BAR, breakAt=2*BAR, stop=110, level=98,
                     direct=dict(status="open", entry=100, entryAt=2*BAR,
                                 qty=1, stop=110, target=95))
        advance(event, bars, 3*BAR, quote, allow_entries=False)
        self.assertEqual(event["direct"]["reason"], "target")
        self.assertNotIn("retest", event)
        self.assertNotIn("twoCloses", event)


class RoutingTest(unittest.TestCase):
    def test_route_requires_current_matching_contract_and_price(self):
        from unittest.mock import patch
        import pump_reversal as pump
        clock = 18 * BAR
        symbols = ["SPACE", "BTW", "OLD"]
        contracts = [dict(instId=s+"-USDT-SWAP", state="live", ctType="linear",
                          settleCcy="USDT", ctVal="1", ctValCcy=s) for s in symbols]
        tickers = [dict(instId=row["instId"], open24h="1", last="1.1", ts=clock)
                   for row in contracts]
        discoveries = {s+"USDT":dict(at=clock, price=1.1, source="CoinGecko") for s in symbols+["EVAA"]}
        discoveries["BTWUSDT"]["price"] = 2
        discoveries["OLDUSDT"]["at"] -= BAR
        state = {}
        with patch.object(pump, "read", side_effect=[contracts,tickers]), patch.object(pump, "now", return_value=clock), patch.object(pump, "candles", side_effect=ValueError("fixture")):
            pump.venue_scan("OKX",state,clock,discoveries)
        self.assertEqual([e["symbol"] for e in state["events"]], ["SPACE-USDT-SWAP"])
        self.assertEqual(state["routes"]["EVAAUSDT"]["status"], "noCurrentMatch")
        self.assertEqual(state["routes"]["BTWUSDT"]["status"], "priceMismatch")
        self.assertEqual(state["routes"]["OLDUSDT"]["status"], "staleDiscovery")


class TwoCloseTest(unittest.TestCase):
    def test_forward_confirmation(self):
        base = [(98,100,96,99,200)] * 20
        for missing in (True,False):
            event = dict(start=BAR,cursor=BAR)
            def update(n, candle):
                end = n*BAR
                book = dict(observedAt=end+100,bid=94.8,ask=94.9,bidQty=100,askQty=100)
                advance(event,base+[candle],end,None if missing and n==6 else book)
            update(2,(101,102,97,99,400))
            update(3,(98,99,94,95,100))
            update(4,(95,98,94,97,100))
            update(5,(97,98,94,95,100))
            self.assertNotIn("twoCloses",event)
            update(6,(95,96,94,95,100))
            leg=event["twoCloses"]
            self.assertEqual(leg["status"],"noQuote" if missing else "open")
            if not missing:
                self.assertEqual(leg["entry"],94.8)
                self.assertEqual(leg["entryAt"],6*BAR+100)
            self.assertNotIn("direct",event)
