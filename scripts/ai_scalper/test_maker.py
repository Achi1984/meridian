import asyncio
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from engine import fill
from maker import Maker, MAKER_FEE
from service import Ledger, serve
from status_api import project
from test_sentinel import batch, market


def prepared(d=1, shift=.4, cash=1000):
    m = Maker()
    m.bot.cash = m.bot.equity = m.bot.day_start = cash
    for i in range(1,301):
        m.observe(batch(i))
    m.observe(market(301,d))
    g = market(302,d,shift)
    g[0]["sellLow"] = [98,100]
    g[0]["buyHigh"] = [105,100]
    m.observe(g)
    return m


def trade(m, d=1, qty=15, after=True, touch=False, ts=303):
    g = market(ts,d)
    key = "sellLow" if d == 1 else "buyHigh"
    g[0][key] = [m.order["price"] - (0 if touch else .01*d),qty]
    g[0]["bookMs"] = ts*1000-100
    g[0][key+"Ms"] = ts*1000-(200 if after else 50)
    return g


class MakerTest(unittest.TestCase):
    def test_fill_both_directions_and_costs(self):
        for d in (-1,1):
            m = prepared(d)
            self.assertIsNone(m.bot.pos)
            px, qty = m.order["price"], m.order["qty"]
            m.observe(trade(m,d))
            self.assertEqual(m.bot.pos["entry"],px)
            self.assertEqual(m.bot.fees,px*qty*MAKER_FEE)
            m.observe(market(304,d,1.4))
            self.assertEqual(m.bot.pending,"Ziel")
            g = market(305,d,1.3)
            m.observe(g)
            exit_px, fee, _, _ = fill(g[0],-d,qty)
            self.assertAlmostEqual(m.bot.cash-1000,d*(exit_px-px)*qty-fee-px*qty*MAKER_FEE)
            self.assertEqual(m.summary()["trades"],1)
            self.assertEqual(m.taker.trades,1)

    def test_touch_and_timeout(self):
        m = prepared()
        m.observe(trade(m,touch=True))
        for t in range(304,313):
            m.observe(market(t))
        self.assertEqual((m.orders,m.filled,m.expired,m.bot.fees),(1,0,1,0))
        self.assertIsNotNone(m.taker.pos)

    def test_last_bucket_and_partial(self):
        m = prepared()
        for t in range(303,312):
            m.observe(market(t))
        m.observe(trade(m,qty=.02505,ts=312))
        self.assertAlmostEqual(m.bot.pos["qty"],.025)
        self.assertEqual((m.partial,m.filled,m.expired),(1,1,0))
        self.assertIsNone(m.order)
        for t in range(313,323):
            m.observe(market(t,shift=.35))
        self.assertEqual((m.sampled,m.adverse),(1,1))

    def test_same_size_and_cross(self):
        m = prepared(cash=970)
        self.assertEqual(m.order["qty"],m.taker.pos["qty"])
        m = prepared(shift=.38)
        self.assertEqual(m.cancelled,1)
        self.assertIsNone(m.order)
        self.assertIsNotNone(m.taker.pos)

    def test_old_book_never_triggers_stop(self):
        m = prepared()
        g = trade(m,after=False)
        g[0]["asks"],g[0]["bids"]=batch(303)[0]["asks"],batch(303)[0]["bids"]
        m.observe(g)
        self.assertIsNone(m.bot.pending)
        m.observe(market(304))
        self.assertIsNone(m.bot.pending)

    def test_gap_cancels_or_exits(self):
        m = prepared()
        m.observe(trade(m,ts=304))
        self.assertEqual((m.cancelled,m.filled,m.taker.trades),(1,0,1))
        self.assertEqual(m.summary()["window"],1)
        m = prepared()
        m.observe(trade(m))
        m.observe(market(305))
        self.assertEqual((m.bot.trades,m.taker.trades),(1,1))
        self.assertIsNone(m.sample)

    def test_paper_api_and_isolation(self):
        path = Path(self.enterContext(tempfile.TemporaryDirectory()))
        db = Ledger(path,True)
        self.addCleanup(db.close)
        db.maker = Maker()
        async def groups():
            yield batch(1)
        with patch("service.batches",groups):
            asyncio.run(serve(db,1))
        raw = json.loads((path/"status.json").read_bytes())
        raw["maker"]["secret"] = "excluded"
        self.assertNotIn("secret",json.loads(project(json.dumps(raw)))["maker"])
        raw["maker"]["fees"] = float("nan")
        self.assertNotIn("maker",json.loads(project(json.dumps(raw))))
        db.publish("depth")
        self.assertEqual(json.loads(project((path/"status.json").read_bytes()))["maker"]["state"],"Datenstopp")
