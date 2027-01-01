import unittest
from unittest.mock import patch
from maker_depth import PairedMaker, size
from maker import Maker, MAKER_FEE
from test_maker import market, trade, batch
from engine import fill
from status_api import maker_view


def liquid(g,d,qty):
    for level in g[0]["bids" if d == 1 else "asks"]:
        level[1] = qty/5
    return g


def ready(d=1):
    m = PairedMaker()
    for ts in range(1,301):
        m.observe(batch(ts))
    m.observe(market(301,d))
    m.observe(market(302,d))
    return m


class DepthTest(unittest.TestCase):
    def test_sizing(self):
        m = ready()
        h = list(m.hist["BTC"])
        liquid([h[-3]],1,10)
        self.assertEqual(size(m.order,h,1000),2)
        self.assertEqual(size(m.order,h,-11),0)
        h[-3]["executionReady"]=False
        self.assertEqual(size(m.order,h,1000),0)

    def test_equal_high_liquidity(self):
        for d in (1,-1):
            m = ready(d)
            for g in [trade(m,d,qty=2),market(304,d,1.4),market(305,d,1.3)]:
                m.observe(g)
            row=m.summary()
            self.assertEqual(row["trades"],1)
            self.assertEqual(row["depth"]["realized"],row["net"])
            self.assertEqual(row["depth"]["fees"],row["fees"])
            self.assertEqual(row["depth"]["trades"],1)
            self.assertEqual(maker_view(dict(maker=row,asof=305))["depth"],row["depth"])
            row["depth"]["fees"]=float("nan")
            self.assertNotIn("depth",maker_view(dict(maker=row,asof=305)))

    def test_partial_and_costs_both_directions(self):
        for d in (-1,1):
            m=ready(d)
            m.observe(trade(m,d,qty=3))
            a=m.depth_test
            px=a.pos["entry"]
            m.observe(liquid(market(304,d),d,1))
            self.assertIsNone(a.mark)
            self.assertEqual(a.pending,"trim")
            g=liquid(market(305,d),d,2)
            m.observe(g)
            self.assertEqual(a.partial,1)
            self.assertEqual(a.trades,0)
            self.assertAlmostEqual(a.pos["qty"],2.5)
            self.assertIsNone(a.mark)
            first=fill(g[0],-d,.5)
            m.observe(market(306,d,1.5))
            self.assertEqual(a.pending,"exit")
            g2=liquid(market(307,d,1.5),d,1)
            m.observe(g2)
            self.assertEqual(a.pending,"exit")
            self.assertAlmostEqual(a.pos["qty"],1.5)
            self.assertEqual(a.partial,2)
            second=fill(g2[0],-d,1)
            g3=market(308,d,1.4)
            m.observe(g3)
            last=fill(g3[0],-d,1.5)
            cost=px*3*MAKER_FEE+first[1]+second[1]+last[1]
            pnl=d*(first[0]*.5+second[0]+last[0]*1.5-3*px)-cost
            self.assertAlmostEqual(a.fees,cost)
            self.assertAlmostEqual(a.cash-1000,pnl)
            self.assertEqual(a.trades,1)
            self.assertIsNone(a.pos)

    def test_no_fill_on_observation_and_exit_on_gap(self):
        m=ready()
        m.observe(trade(m,qty=2))
        m.observe(liquid(market(304),1,1))
        g=market(305)
        g[0]["executionReady"]=False
        m.observe(g)
        self.assertEqual(m.depth_test.pos["qty"],2)
        m.observe(market(308))
        self.assertIsNone(m.depth_test.pos)

    def test_no_interference(self):
        a,b=PairedMaker(),Maker()
        with patch.object(a.depth_test,"observe",side_effect=RuntimeError):
            with self.assertLogs(level="ERROR"):
                a.observe(batch(1))
        b.observe(batch(1))
        self.assertEqual(a.summary()["depth"]["state"],"Datenstopp")
        self.assertEqual({k:v for k,v in a.summary().items() if k!="depth"},b.summary())

    def test_dynamic_size_at_submission(self):
        m=PairedMaker()
        for ts in range(1,301):
            m.observe(batch(ts))
        m.observe(market(301))
        m.observe(liquid(market(302),1,10))
        self.assertAlmostEqual(m.depth_test.order["qty"],2)
        m.observe(trade(m))
        self.assertGreater(m.bot.pos["qty"],m.depth_test.pos["qty"])
        self.assertEqual(m.depth_test.reduced,1)

    def test_closed_pnl_and_limit(self):
        m=ready()
        m.observe(trade(m,qty=3))
        v=m.depth_test
        v.pending="exit"
        g=market(304)
        for level in g[0]["bids"]:
            level[0]-=10
        m.observe(g)
        self.assertTrue(v.paused)
        self.assertEqual(v.trades,1)
