"""Regression cases for exchange time, delivery order, skipped buckets and fills."""
import unittest
from unittest.mock import patch

from engine import Bot, eligible
from feed import Seconds, CONTRACT
from maker import Maker
from sentinel import veto
from test_engine import batch
from test_feed import book
from test_maker import prepared, trade


class ContinuityTests(unittest.TestCase):
    def test_repeated_eth_sol_predecision_then_real_eth_hole(self):
        m, clock = Maker(), Seconds(1000)
        with patch("feed.logger.warning"):
            for t in range(1001, 1351):
                for s in CONTRACT:
                    if t == 1320 and s == "ETH":
                        continue
                    if t % 40 == 1:
                        clock.receive(s,"funding-rate",dict(ts=(t-1)*1000,fundingRate=0,fundingTime=8000000))
                    age = 650 if s != "BTC" and t%10 == 0 else 100
                    clock.receive(s,"books5",book(t*1000-age))
                group = clock.close_or_skip()
                if group:
                    m.observe(group)
                    clock.delivered_ms = t*1000+430
                if t == 1319:
                    self.assertEqual(m.summary()["state"],"Bereit")
                    self.assertEqual([len(h) for h in m.hist.values()],[301]*3)
                if t == 1320:
                    self.assertFalse(group)
        self.assertEqual([len(h) for h in m.hist.values()],[301,30,301])
        self.assertEqual(m.summary()["state"],"Bereit")
        self.assertGreater(m.observed_only["ETH"], 25)
        self.assertEqual([e["ts"] for e in m.hist["SOL"]],list(range(1050,1351)))
        self.assertFalse(m.orders)

    def test_cancel_only_affected_limit(self):
        for index in (0,1,2):
            m = prepared()
            g = trade(m)
            g[index]["executionReady"] = False
            m.observe(g)
            self.assertEqual(m.cancelled, int(index==0))
            self.assertEqual(m.filled, int(index!=0))
            self.assertEqual(m.summary()["window"],301)

    def test_no_fill_until_new_book(self):
        b = Bot("S1")
        e = batch(1)[0]
        e["executionReady"] = False
        self.assertFalse(eligible(e))
        self.assertEqual(veto([e],1,b),"Datenlücke")
        b.enter(e,1)
        self.assertIsNone(b.pos)
        b.pending = ("BTC",1)
        b.step(1,{"BTC":e},[],[])
        self.assertFalse(b.pos)
        b.enter(batch(2)[0],1)
        b.pending = "Stop"
        log = []
        b.step(3,{"BTC":dict(e,ts=3)},[],log)
        self.assertEqual(b.pending,"Stop")
        self.assertFalse(log)
        b.step(4,{"BTC":batch(4)[0]},[],log)
        self.assertEqual((log[0]["reason"],log[0]["ts"]),("Stop",4))

    def test_wrong_market_or_timestamp_is_not_bridged(self):
        for patch_row in (dict(symbol="ETH"),dict(ts=4),dict(bookMs=1001),dict(executionReady=True)):
            m = Maker()
            m.observe(batch(1))
            group = batch(3)
            old = dict(batch(2)[0],executionReady=False,bookMs=1900)
            old.update(patch_row)
            group[0]["makerHistory"] = [old]
            m.observe(group)
            self.assertEqual(m.summary()["window"],1)
