import json
import unittest
from volume_attribution import summarize


def report(ts, pnl, count, total, cutoff=10):
    case = dict(ts=ts, symbol="BTC", fillTs=ts+1, depthFilled=True,
                depthCloseTs=ts+2, depthPnl=pnl)
    return json.dumps(dict(mode="paper", historicalThrough=cutoff, tapeLagSeconds=0,
                           volume=dict(start=1, asof=ts+2, version=3, lastClosedBlock=case,
                                       volBlockedDepthClosed=count, volBlockedDepthPnl=total,
                                       volBlockedOrders=count+1, openBlockedCases=[])))


class AttributionTest(unittest.TestCase):
    def test_repeated_reports_boundary_and_missed_profit(self):
        rows = [report(10,-1,1,-1)]*3 + [report(20,-2,2,-3), report(30,0.5,3,-2.5)]
        r = summarize(rows)
        self.assertEqual(r["replay"]["closed"],1)
        self.assertEqual(r["forward"],dict(closed=2,avoidedLoss=2,missedProfit=.5,netBenefit=1.5))

    def test_missing_case(self):
        with self.assertRaises(ValueError):
            summarize([report(20,-2,2,-3)])

    def test_conflict(self):
        with self.assertRaises(ValueError):
            summarize([report(10,-1,1,-1), report(10,-2,1,-2)])

    def test_restart(self):
        with self.assertRaises(ValueError):
            summarize([report(10,-1,1,-1), report(20,-2,2,-3,15)])

    def test_observed_amounts(self):
        r = summarize([report(1,-.001947,1,-.001947),report(20,-2.096962,2,-2.098909),
                       report(30,-.935922,3,-3.034831)])
        self.assertEqual(str(r["forward"]["netBenefit"]),"3.032884")
        self.assertEqual(r["forward"]["missedProfit"],0)
