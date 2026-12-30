"""Standard library checks for both decision rules and the exported snapshot."""
import csv
import unittest
from collections import Counter

from build import LIMIT, REPORT, UNDECIDED, judge, metrics, review_time, verify_spot


def read(name):
    with (REPORT / name).open(encoding="utf-8") as file:
        return list(csv.DictReader(file))


class DecisionTest(unittest.TestCase):
    def test_activity_before_inactivity(self):
        closed="2026-11-30T09:00:00Z"
        through="2026-12-30T09:00:00Z"
        self.assertEqual(review_time(closed,None,None,through)[-1],"30 Tage – Owner")
        for at,gaps in [("2026-12-30T08:59:59Z",False),(through,True),(None,False)]:
            self.assertEqual(review_time(closed,None,None,at,gaps)[-1],"30 Tage – Beleg prüfen")
        self.assertEqual(review_time(None,None,None,through),(None,)*4)
        newer="2026-12-01T10:00:00Z"
        self.assertEqual(review_time(closed,newer,None,through),
                         (newer,"Einstieg oder Ausführung","2026-12-31",None))
        with self.assertRaises(ValueError):
            review_time(closed,"2026-12-30T10:00:00Z",None,through)

    def test_owner_rules(self):
        for n, net, pf, ex3, year, result in [
            (29,-1,0.2,-4,None,UNDECIDED),
            (30,-1,None,None,None,"STOPPEN"),
            (30,1,0.9,1,None,"STOPPEN"),
            (30,1,1.3,0,None,UNDECIDED),
            (30,1,1.3,0.1,None,"BEHALTEN"),
            (30,1,1.3,0.1,-1,"STOPPEN"),
            (None,None,None,None,None,UNDECIDED),
        ]:
            self.assertEqual(judge(n,net,pf,ex3,year),result)

    def test_factor_and_concentration(self):
        m = metrics([{"net":n} for n in (12,-5,2,-1)])
        self.assertAlmostEqual(m["profit_factor"],14/6)
        self.assertEqual(m["ex_top3"],-6)
        self.assertIsNone(metrics([{"net":1}])["profit_factor"])
        with self.assertRaises(ValueError):
            metrics([{"net":float("nan")}])

    def test_spot_depth_reconciliation(self):
        trade = dict(eventId="1", entryAt=1, exitAt=2, sellBase="2", costUSDT="100",
                     entryQuote=dict(budget="100",unspentQuote="0",feeBpsAssumption="20"),
                     lastExitQuote=dict(fullSizeBase="2",grossUSDT="101"),netPnlUSDT="0.798")
        self.assertTrue(verify_spot([trade]))
        self.assertFalse(verify_spot([trade,trade]))
        self.assertFalse(verify_spot([dict(trade,netPnlUSDT="1")]))


class SnapshotTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.jobs=read("workflows.csv")
        cls.rows=read("variants.csv")

    def test_schedule_scope(self):
        self.assertEqual(len(self.jobs),99)
        self.assertEqual(Counter(x["state"] for x in self.jobs),{"active":75,"disabled_manually":24})
        self.assertEqual(sum(r["state"]=="active" and r["cron"]=="True" for r in self.jobs),69)
        self.assertEqual(len({(v["workflow"],v["variant"]) for v in self.rows}),len(self.rows))

    def test_followups_and_historical_coverage(self):
        self.assertEqual(len(self.rows),316)
        self.assertEqual(sum(r["state"]=="active" and r["cron"]=="False" for r in self.jobs),6)
        direction=[x for x in self.rows if x["workflow"]=="btc-direction-forward.yml"]
        self.assertEqual(len(direction),3)
        self.assertTrue(all(x["run_id"]=="52851149176" for x in direction))
        self.assertFalse(any(x["variant"]=="ME1" for x in self.rows))
        past=[x for x in self.rows if x["workflow"]=="forward-lab.yml"]
        self.assertEqual(len(past),18)
        self.assertEqual(sum(int(x["closed"]) for x in past),6696)
        for x in past:
            self.assertEqual(x["run_status"],"failure")
            self.assertEqual(x["data_utc"][:10],"2026-12-26")
            self.assertEqual(x["verdict"],UNDECIDED)
            self.assertEqual(x["usable"],"False")

    def test_no_conflation(self):
        stopped=[v for v in self.rows if v["verdict"]=="STOPPEN"]
        self.assertEqual(len(stopped),12)
        self.assertEqual(len({v["strategy_id"] for v in stopped}),10)
        self.assertTrue(all(v["usable"]=="True" and v["state"]!="disabled_manually" for v in stopped))
        for v in self.rows:
            self.assertNotEqual(v["evidence"],"Journal weicht ab")
            if v["proxy_365_net"] or v["pre_funding_only"]:
                self.assertEqual(v["verdict"],UNDECIDED)
            if v["state"]=="disabled_manually":
                self.assertEqual(v["action"],"Nur archivieren")
            if v["verdict"]==UNDECIDED and v["action"]!="Nur archivieren":
                self.assertTrue(v["end_date"] and v["end_date"]<=LIMIT)

    def test_deduplicated_review(self):
        active=[r for r in self.rows if r["state"]=="active"
                and r["action"]!="Nur archivieren" and r["verdict"]!="GESCHÜTZT"]
        rows={r["strategy_id"]:r for r in active}
        self.assertEqual((len(active),len(rows)),(246,244))
        self.assertEqual(Counter(r["verdict"] for r in rows.values()),{"STOPPEN":10,UNDECIDED:234})
        due={k for k,r in rows.items() if r["action"]=="30 Tage – Owner"}
        self.assertEqual(due,{"btc-funding-carry/always","btc-funding-carry/filtered"})
        self.assertTrue(all(rows[k]["verdict"]==UNDECIDED for k in due))
        archived=[r for r in self.rows if r["strategy_id"].startswith(("btc-compound-paper/Long/",
                                                                       "btc-compound-paper/longStop/"))]
        self.assertEqual(len(archived),6)
        self.assertTrue(all(r["action"]=="Nur archivieren" for r in archived))
        self.assertEqual(rows["btc-funding-carry/always"]["review_anchor_utc"],"2026-11-29T17:00:00Z")
        self.assertEqual([k for k,r in rows.items() if r["action"]=="30 Tage – Beleg prüfen"],
                         ["wallet-paper/confirmation"])
        self.assertEqual(rows["wallet-paper/copy"]["review_30d"],"2027-01-02")
        self.assertEqual(rows["top100-runner-paper/runnerV2/control"]["review_30d"],"2027-01-29")
        self.assertEqual(rows["okx-fib-demo/demo/4H"]["review_30d"],"")
        self.assertEqual(rows["okx-fib-demo/paper/30m"]["review_30d"],"2027-01-02")
        self.assertEqual(sum(r["review_basis"]=="Einstieg oder Ausführung" for r in rows.values()),21)
        self.assertEqual(sum(not r["review_30d"] for r in rows.values()),54)
        for r in self.rows:
            if r["action"] in ("Nur archivieren","Nicht anfassen"):
                self.assertFalse(r["review_30d"] or r["review_anchor_utc"] or r["review_basis"])

    def test_key_balances(self):
        values={r["strategy_id"]:r for r in self.rows}
        for name,closed,net in [
            ("top100-runner-paper/Stable/baseline",80,-52.698756556),
            ("top100-runner-paper/Stable/excludeUsdStablecoins",80,-60.002429675),
            ("btc-regime-hybrid/longOnly/compound",14,-53.550047553),
            ("maker108/maker108",32,-279.756445199),
            ("volume176/V12.176",8,-2.506772329),
        ]:
            self.assertEqual(int(values[name]["closed"]),closed)
            self.assertAlmostEqual(float(values[name]["net_closed"]),net)
        self.assertEqual(values["short-radar/Daytrader"]["net_closed"],"")
        self.assertEqual(values["btc-scalp-paper/BTC 1m"]["profit_factor"],"")
        self.assertEqual(values["btc-regime-hybrid/longOnly/compound"]["verdict"],UNDECIDED)


if __name__=="__main__":
    unittest.main()
