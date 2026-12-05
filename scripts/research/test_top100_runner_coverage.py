import unittest
from datetime import datetime, timezone

from top100_runner_coverage import STEP, DAY, update_coverage

T = 1800000000000


def iso(t):
    return datetime.fromtimestamp(t/1000, timezone.utc).isoformat()


class CoverageTest(unittest.TestCase):
    def setUp(self):
        self.report = dict(observedAt=iso(T), assets=[dict(id="coin", rank=1, fresh=True,
            rankObservedAt=iso(T), intervals=dict(market=dict(exchange="okx", symbol="AAA-USDT",
                quote="USDT", base="AAA")))])
        self.data = dict(exchange="okx", symbol="AAA-USDT", quote="USDT", bars=[])
        self.source = dict(observations=dict(series={"coin":self.data}))
        self.state = {}
        self.events = []
        self.start = self.step(T)["active"]["startAt"]

    def step(self, now):
        return update_coverage(self.state, self.source, self.events, now, "pin", self.report)

    def test_freeze_and_signal_timing(self):
        s = self.start
        self.report["assets"] = []
        self.data["bars"] = [[s, 100, 112], [s+STEP,112,121], [s+2*STEP,121,160]]
        self.events.append(dict(type="breakout", rank=2, id="coin", detectedAt=iso(s+STEP+1000)))
        result = self.step(s+2*STEP)["active"]
        row, = result["runners"]
        self.assertEqual((row["detectionStatus"], row["moveAtSignalPct"], row["maxObservedGainPct"]),
                         ("signal_by_threshold", 12, 21))
        self.assertEqual(result["unknownRanks"], 99)

    def test_missing_and_no_signal(self):
        s = self.start
        self.data["bars"] = [[s, 100, 100], [s+2*STEP, 98, 121]]
        result, = self.step(s+DAY)["recentCompleted"]
        self.assertEqual(result["missingCloses"], 286)
        self.assertEqual(result["runners"][0]["detectionStatus"], "no_recorded_signal")

    def test_wrong_market_or_missing_open_remains_unresolved(self):
        self.data.update(symbol="BAD-USDT", bars=[[self.start, 100, 150]])
        result, = self.step(self.start+DAY)["recentCompleted"]
        self.assertEqual((result["unresolved"], result["observedRunners"]), (1,0))
