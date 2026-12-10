import unittest
from urllib.error import HTTPError
from whale_copy_observer import update_signal_history, observation_ready, record_retry_after, HOUR, SEED, extract_fills, funding_receipts, reconcile, run, trend_at

def fill(at, tid, side, size, start):
    return dict(coin="BTC", time=at,tid=tid,oid=tid+100,side=side,px="50000",sz=str(size),
                startPosition=str(start),dir="test",closedPnl="0",fee=".01")


class Market:
    def __init__(self):
        self.at = 5000*HOUR + HOUR//2
        self.qty = "0"
        self.fills = []
        self.roster = [SEED]
        self.quote = True

    def discovery(self, state, now):
        state["candidates"] = {SEED:dict(paperEligible=True)}
        return self.roster

    def request(self, q):
        kind = q["type"]
        if kind == "clearinghouseState":
            return dict(time=self.at-100,assetPositions=[dict(position=dict(coin="BTC",szi=self.qty))])
        if kind == "userFillsByTime":
            return self.fills
        if kind == "candleSnapshot":
            end = self.at//HOUR*HOUR
            return [dict(t=t,T=t+HOUR-1,c=i+1,s="BTC",i="1h")
                    for i,t in enumerate(range(end-20*HOUR,end,HOUR))]
        if kind == "l2Book" and self.quote:
            return dict(coin="BTC",time=self.at-10,levels=[[dict(px="49999",sz="2")],[dict(px="50000",sz="2")]])
        raise ValueError(kind)

    def poll(self, state):
        return run(state,self.request,lambda:self.at,self.discovery)


class ObserverTests(unittest.TestCase):
    def test_rate_limit_followup_never_backfills_entry(self):
        state, m = {}, Market()
        m.poll(state)
        m.at += 60_000
        m.qty = "1"
        m.fills = [fill(m.at-200,4,"B",1,0)]
        def limited(payload):
            if payload["type"] == "l2Book":
                raise HTTPError("https://api.hyperliquid.xyz/info",429,"limited",{"Retry-After":"90"},None)
            return m.request(payload)
        missing = run(state,limited,lambda:m.at,m.discovery)
        self.assertFalse(observation_ready(missing))
        self.assertEqual(missing["retryAfter"],m.at+90_000)
        m.at += 90_000
        m.fills = []
        fresh = m.poll(state)
        self.assertTrue(observation_ready(fresh))
        self.assertTrue(all(not a["fills"] for a in state["books"]["accounts"].values()))
        fresh["quote"]["at"] -= 31_000
        self.assertFalse(observation_ready(fresh))

    def test_retry_after_http_date(self):
        receipt = {}
        exc = HTTPError("https://api.hyperliquid.xyz/info",429,"limited",
                        {"Retry-After":"Thu, 01 Jan 1970 01:00:00 GMT"},None)
        record_retry_after(receipt,exc,0)
        self.assertEqual(receipt["retryAfter"],HOUR)

    def test_signal_history_records_first_event_once_and_counts_only_known_entries(self):
        state, m = {}, Market()
        baseline=m.poll(state)
        update_signal_history(state,baseline,"1.json")
        self.assertEqual(state["signalHistory"]["entries"],0)
        m.at += 60_000
        m.qty = "1"
        m.fills = [fill(m.at-200,4,"B",1,0)]
        seen=m.poll(state)
        update_signal_history(state,seen,"2.json")
        self.assertEqual(len(seen["observations"][SEED]["paperFills"]["direct"]),1)
        m.at += 210_000
        m.qty = "-1"
        m.fills = [fill(m.at-130_000,5,"A",2,1)]
        update_signal_history(state,m.poll(state),"3.json")
        h=state["signalHistory"]
        self.assertEqual((h["entries"],h["timely"]),(2,1))
        self.assertEqual((h["first"]["receipt"],h["latest"]["receipt"]),("2.json","3.json"))

    def test_fill_chain_and_truncation(self):
        rows = [fill(10,2,"B",1,1),fill(10,1,"B",1,0)]
        fills = extract_fills(rows+rows,0,20)
        self.assertTrue(reconcile(fills,0,2)[0])
        self.assertFalse(reconcile(fills,3,2)[0])
        self.assertFalse(reconcile(fills+[fill(11,3,"A",2,2)],0,0)[0])
        with self.assertRaises(ValueError):
            extract_fills([rows[0]]*2000,0,20)

    def test_causal_trend(self):
        rows = {i*HOUR:i+1 for i in range(21)}
        self.assertEqual(trend_at(rows,20*HOUR+1),1)
        del rows[0]
        self.assertIsNone(trend_at(rows,20*HOUR+1))

    def test_roster_exit_retry_and_readmission(self):
        state, m = {}, Market()
        self.assertTrue(m.poll(state)["seedSampled"])
        m.at += 60_000
        m.qty = "1"
        m.fills = [fill(m.at-200,4,"B",1,0)]
        seen=m.poll(state)["observations"][SEED]
        self.assertEqual(seen["fills"][0]["oid"],104)
        self.assertTrue(all(x==["filled"] for x in seen["decision"]["decisions"].values()))
        m.roster=[]
        m.at += 60_000
        m.qty = "0"
        m.fills = [fill(m.at-200,5,"A",1,1)]
        m.quote=False
        m.poll(state)
        account=next(iter(state["books"]["accounts"].values()))
        self.assertGreater(account["positions"][SEED]["qty"],0)
        m.at += 60_000
        m.quote=True
        m.poll(state)
        self.assertEqual(account["positions"][SEED]["qty"],0)
        m.at += 60_000
        self.assertFalse(m.poll(state)["seedSampled"])
        m.at += 60_000
        m.roster=[SEED]
        m.qty="2"
        seen=m.poll(state)["observations"][SEED]
        self.assertEqual(seen["decision"]["action"],"initial")
        self.assertEqual(account["positions"][SEED]["qty"],0)

    def test_funding_witness(self):
        at = 1234*HOUR
        def request(q):
            if q["type"]=="fundingHistory":
                return [dict(time=at+9,coin="BTC",fundingRate="0.00001")]
            return [dict(time=at+9,delta=dict(coin="BTC",szi="2",fundingRate="0.00001",usdc="-1"))]
        receipts,witness=funding_receipts([SEED],at-1,at+5000,request)
        self.assertEqual(receipts,[dict(at=at,rate=0.00001,cashPerBTC=-0.5)])
        self.assertEqual(witness[0]["wallet"],SEED)


    def test_zero_funding_requires_matching_zero_cash(self):
        at = 1234*HOUR
        for cash, expected in [("0",1),("1",0)]:
            def request(q):
                if q["type"]=="fundingHistory":
                    return [dict(time=at+9,coin="BTC",fundingRate="0")]
                return [dict(time=at+9,delta=dict(coin="BTC",szi="-2",fundingRate="0",usdc=cash))]
            receipts,_ = funding_receipts([SEED],at-1,at+5000,request)
            self.assertEqual(len(receipts),expected)
            if receipts:
                self.assertEqual(receipts[0]["cashPerBTC"],0)
