import unittest
from rf import *

D="2026-06-01T12:00:00Z"
U=dict(event_at="2026-06-01T10:00:00Z",known_at="2026-06-01T11:00:00Z",
       announced_at="2026-05-01T00:00:00Z",release_at="2026-06-05T00:00:00Z",
       source="synthetic",unlock_tokens=5,circulating_tokens=100)

class ResearchTests(unittest.TestCase):
    def test_rf01_unlock(self):
        self.assertAlmostEqual(unlock_fraction(U,D),.05)
        self.assertEqual(unlock_candidate(.05),PASS)
        self.assertEqual(unlock_candidate(.0499),KILL)
        self.assertIsNone(unlock_fraction(dict(U,circulating_tokens=0),D))
    def test_rf01_vintage(self):
        self.assertIsNone(unlock_fraction(dict(U,known_at="2026-06-02T00:00:00Z"),D))
        self.assertIsNone(unlock_fraction(dict(U,announced_at="2026-06-02T00:00:00Z"),D))
        self.assertIsNone(unlock_fraction(dict(U,event_at="2026-05-30T00:00:00Z"),D))
        self.assertIsNone(unlock_fraction(dict(U,source=""),D))
        self.assertEqual(unlock_fraction(dict(U,release_at="2026-06-10T00:00:00Z"),D),0)
    def test_rf02_incremental(self):
        self.assertAlmostEqual(relative_weakness(-.05,.01,.02,-.01),-.04)
        self.assertEqual(unlock_weakness(.05,-.04,.0001,.02,.01),PASS)
        self.assertEqual(unlock_weakness(0,-.04,.0001,.02,.01),KILL)
        self.assertEqual(unlock_weakness(.05,-.04,None,.02,.01),UNAVAILABLE)
    def test_rf03_symmetric(self):
        self.assertEqual(funding_reversal(.001,.01,-.01),"SHORT")
        self.assertEqual(funding_reversal(-.001,.01,.01),"LONG")
        self.assertEqual(funding_reversal(.001,-.01,-.01),"FLAT")
        self.assertEqual(funding_reversal(float("nan"),.01,.01),UNAVAILABLE)
    def test_rf04_cashflows(self):
        self.assertEqual(funding_cashflow("LONG",1000,.001),-1)
        self.assertEqual(funding_cashflow("SHORT",1000,.001),1)
        self.assertEqual(funding_cashflow("SHORT",1000,-.001),-1)
        self.assertEqual(spot_perp_pnl(100,110,101,110,10,3,2),11)
    def test_rf04_schedule(self):
        a,b="2026-06-01T00:00:00Z","2026-06-01T13:00:00Z"
        t1,t2="2026-06-01T04:00:00Z","2026-06-01T12:00:00Z"
        ev=[dict(settlement_at=t,known_at=t,notional=n,rate=r) for t,n,r in [(t1,1000,.001),(t2,2000,-.002)]]
        self.assertEqual(settled_funding("SHORT",ev,a,b,[t1,t2]),-3)
        with self.assertRaises(ValueError):settled_funding("SHORT",ev[:1],a,b,[t1,t2])
        with self.assertRaises(ValueError):settled_funding("SHORT",ev+ev,a,b,[t1,t2])
        with self.assertRaises(ValueError):settled_funding("SHORT",[],a,b,[t1])
        with self.assertRaises(ValueError):settled_funding("SHORT",ev,a,b,[a,t1,t2])
        self.assertEqual(settled_funding("SHORT",[],a,b,[]),0)
    def test_rf05_float(self):
        self.assertEqual(float_ratio(50,500),.1)
        self.assertIsNone(float_ratio(500,50))
        self.assertEqual(low_float_candidate(.2,.05,-.02),PASS)
        self.assertEqual(low_float_candidate(.9,.05,-.02),KILL)
    def test_rf06_liquidations(self):
        self.assertEqual(liquidation_distance(100,90,"LONG"),.1)
        self.assertEqual(liquidation_distance(100,110,"SHORT"),.1)
        self.assertLess(liquidation_distance(100,105,"LONG"),0)
        self.assertIsNone(liquidation_distance(100,None,"SHORT"))
        self.assertEqual(cascade_indicator(5,100,-.1),WARN)
    def test_rf07_size(self):
        self.assertAlmostEqual(size_cap(1000,.01,.05,1000,0),200)
        self.assertLess(size_cap(1000,.01,.1,1000,.001),100)
        self.assertIsNone(size_cap(1000,.01,0,1000,0))
    def test_rf08_corr(self):
        x=list(range(20));y=[2*i for i in x];z=[-i for i in x]
        self.assertAlmostEqual(correlation(x,y),1)
        self.assertAlmostEqual(correlation(x,z),-1)
        self.assertIsNone(correlation(x,[1]*20))
        picked,rejected=select_uncorrelated([("a",x),("b",y),("c",z),("d",[1]*20)])
        self.assertEqual(picked,["a","c"]); self.assertEqual(rejected,{"b":KILL,"d":UNAVAILABLE})
    def test_rf09_beta(self):
        x=list(range(20));self.assertAlmostEqual(hedge_beta([2*i for i in x],x),2)
        self.assertIsNone(hedge_beta(x,[0]*20))
    def test_rf10_horizon(self):
        self.assertEqual(funding_horizon(-3,4,2),KILL)
        self.assertEqual(funding_horizon(3,4,2),PASS)
    def test_rf11_order_book(self):
        px,slip=walk_book([(100,1),(102,1)],2,"BUY")
        self.assertEqual(px,101);self.assertAlmostEqual(slip,.01)
        self.assertEqual(walk_book([(100,1),(98,1)],2,"SELL")[0],99)
        self.assertIsNone(walk_book([(100,1)],2,"BUY"))
        self.assertIsNone(walk_book([(100,1),(99,1)],1,"BUY"))
    def test_rf12_breakeven(self):
        p=break_even(20,10,2)
        self.assertAlmostEqual(p,.4)
        self.assertAlmostEqual(expected_net(p,20,10,2),0)
        self.assertGreater(break_even(10,10,12),1)
    def test_rf13_drawdown(self):
        self.assertEqual(drawdown_multiplier(790,1000),.25)
        self.assertEqual(drawdown_multiplier(1000,1000),1)
        self.assertIsNone(drawdown_multiplier(1001,1000))
    def test_rf14_budget(self):
        self.assertEqual(budget_remaining(1000,.03,[8,10],15),-3)
        self.assertIsNone(budget_remaining(1000,.03,[float("nan")],1))
    def test_rf15_validator(self):
        ok=dict.fromkeys(REQUIRED,PASS)
        self.assertTrue(validate(ok)["eligible_for_research"])
        self.assertFalse(validate(ok)["execution_authorized"])
        self.assertEqual(validate({})["verdict"],UNAVAILABLE)
        self.assertEqual(validate(dict(ok,slippage=WARN))["verdict"],WARN)
        self.assertEqual(validate(dict(ok,liquidation=KILL,unlock=UNAVAILABLE))["verdict"],KILL)
        with self.assertRaises(ValueError):validate(dict(ok,net_edge=True))
    def test_review_regressions(self):
        self.assertEqual(drawdown_multiplier(900,1000),.5)
        self.assertEqual(drawdown_multiplier(800,1000),.25)
        self.assertEqual(drawdown_multiplier(950,1000),.75)
        with self.assertRaises(ValueError):
            settled_funding("WRONG",[],"2026-06-01T00:00:00Z",D,[])
        self.assertIsNone(walk_book([(100,.9999999999995)],1,"BUY"))
        self.assertAlmostEqual(break_even(1e308,1e308,0),.5)
        self.assertEqual(funding_horizon(1e308,1e308,0),UNAVAILABLE)
        self.assertIsNone(budget_remaining(1e308,1,[1e308,1e308],0))
        self.assertFalse(number(10**400))
    def test_screen_snapshot(self):
        token=dict(U,asset_id="SYN",market_cap=50,fdv=500)
        market=dict(asset_id="SYN",source="synthetic",event_at="2026-06-01T11:30:00Z",
                    known_at="2026-06-01T11:31:00Z",return_24h=-.05,btc_24h=.01,eth_24h=.02,
                    peers_24h=.01,funding_rate=.001,funding_daily=.001,oi_change_24h=.02,momentum_4h=-.01)
        self.assertEqual(screen_snapshot(D,token,market),{"RF01":PASS,"RF02":PASS,"RF03":"SHORT","RF04":"REFERENCE_ONLY","RF05":PASS})
        self.assertEqual(screen_snapshot(D,token,dict(market,asset_id="OTHER"))["RF02"],UNAVAILABLE)
        self.assertEqual(screen_snapshot(D,token,dict(market,known_at="2026-06-01T12:01:00Z"))["RF03"],UNAVAILABLE)
        self.assertEqual(screen_snapshot(D,dict(token,market_cap=None),market)["RF05"],UNAVAILABLE)
        self.assertEqual(screen_snapshot(D,token,dict(market,funding_rate=None))["RF02"],UNAVAILABLE)
        self.assertEqual(screen_snapshot(D,token,dict(market,funding_rate=None))["RF05"],PASS)
        self.assertEqual(screen_snapshot(D,{},market)["RF03"],"SHORT")
    def test_utc_lock(self):
        for v in ("2027-01-01T00:00:00Z","2026-01-01T00:00:00","2026-01-01T01:00:00+01:00","2020-12-31T23:59:59Z"):
            with self.assertRaises(ValueError): timestamp(v)
        self.assertFalse(observed(U,"2027-01-01T00:00:00Z",24))
        self.assertIsNone(unlock_fraction(dict(U,release_at="2027-01-01T00:00:00Z"),D))

if __name__=="__main__":unittest.main()

