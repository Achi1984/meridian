import unittest

from top100_runner_shadow import update_shadow


class TimingShadowTest(unittest.TestCase):
    def setUp(self):
        self.state = dict(positions={}, closed=[], decisions={})
        self.study = update_shadow(self.state, 10**12)
        self.start = self.study["startedAt"]
        self.end = self.study["cutoffAt"]

    def add(self, ident, detected, delay, pnl):
        at = detected + delay
        self.state["decisions"][ident] = dict(detectedAt=detected, status="paper_entry")
        trade = dict(entryAt=at, eventId=ident)
        if pnl is None:
            self.state["positions"][ident] = trade
        else:
            self.state["closed"].append(dict(**trade, exitAt=at+1, netPnlUSDT=pnl))

    def test_registration_boundary_and_no_interim_evaluation(self):
        self.add("older", self.start-1, 200, "1")
        self.add("fast", self.start, 300000, "1")
        self.add("late", self.start, 300001, "-0.2")
        report = update_shadow(self.state, self.start+400000)["report"]
        self.assertEqual((report["accepted"], report["skipped"], report["completedPairs"]), (1, 1, 2))
        self.assertNotIn("meanPairedDeltaNetUSDT", report)
        self.assertEqual(update_shadow(self.state, self.end)["report"]["status"], "insufficient_evidence")

    def test_first_forty_fill_order_and_cutoff(self):
        self.add("first", self.start, 300001, None)
        for i in range(40):
            self.add(str(i), self.start+400000+i, 0, "0.5")
        report = update_shadow(self.state, self.end)["report"]
        self.assertEqual((report["completedPairs"], report["status"]), (39, "insufficient_evidence"))
        trade = self.state["positions"].pop("first")
        trade.update(netPnlUSDT="-2", exitAt=self.end)
        self.state["closed"].append(trade)
        self.assertEqual(update_shadow(self.state, self.end+100)["report"]["status"], "insufficient_evidence")
        trade["exitAt"] -= 1
        report = update_shadow(self.state, self.end)["report"]
        self.assertEqual((report["criterionMet"], report["meanPairedDeltaNetUSDT"]), (True, "0.05"))
        trade["netPnlUSDT"] = "2"
        report = update_shadow(self.state, self.end)["report"]
        self.assertEqual((report["criterionMet"], report["meanPairedDeltaNetUSDT"]), (False, "-0.05"))
