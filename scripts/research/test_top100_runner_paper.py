import unittest
from datetime import datetime, timezone
from fractions import Fraction

from top100_runner_audit import build_report, reference_close
from top100_runner_paper import MINUTE, advance

T = 1800000000000


def signal(at=T):
    return dict(type="breakout", rank=70, id="algorand", eventId=str(at),
                detectedAt=datetime.fromtimestamp(at/1000, timezone.utc).isoformat(),
                marketStatus="verified", market=dict(exchange="okx", symbol="ALGO-USDT",
                                                     base="ALGO", quote="USDT"))


def feed(at, bid="0.999", size="1000"):
    def get(symbol):
        return (dict(instType="SPOT", state="live", instId=symbol, baseCcy="ALGO",
                     quoteCcy="USDT", tickSz="0.001", lotSz="0.001", minSz="1"),
                dict(ts=str(at), bids=[[bid, size]], asks=[[format(max(1, float(bid)+0.001), ".3f"), "1000"]]))
    return get


class RunnerTest(unittest.TestCase):
    def setUp(self):
        self.state = dict(startedAt=T, cashUSDT="1000", positions={}, closed=[], decisions={})

    def step(self, at, events, **kwargs):
        advance(self.state, events, at, fetch=feed(at, **kwargs), current=lambda: at)

    def test_forward_only_deduplicated_and_full_size_exit(self):
        self.step(T, [signal(T-1), signal()])
        self.assertEqual(len(self.state["decisions"]), 1)
        self.assertEqual(self.state["cashUSDT"], "900")
        self.step(T+MINUTE, [signal()], bid="0.93", size="1")
        self.assertEqual(len(self.state["positions"]), 1)
        self.step(T+2*MINUTE, [signal()], bid="0.93")
        trade, = self.state["closed"]
        self.assertEqual(trade["reason"], "stop")
        self.assertEqual(Fraction(trade["netPnlUSDT"]), Fraction(self.state["cashUSDT"])-1000)
        self.assertEqual(len(self.state["positions"]), 0)

    def test_report_for_cost_skip_and_matched_closed_bar(self):
        item = signal()
        end = T - T % (5*MINUTE)
        series = dict(symbol="ALGO-USDT", exchange="okx", quote="USDT",
                      bars=[[end-5*MINUTE, 1, 0.8, 1], [end, 1, 4, 1]])
        self.assertIsNone(reference_close(dict(series, exchange="binance"), "ALGO-USDT", T))
        advance(self.state, [item], T, fetch=feed(T, bid="0.90"), current=lambda:T,
                series={"algorand":series})
        self.state.update(sourceRevision="fixture", feeBpsPerSide="20")
        row, = build_report(self.state)["signals"]
        self.assertEqual(row["reason"], "round_trip_cost_above_one_percent")
        self.assertEqual(row["delayMs"], 0)
        self.assertEqual(row["changeFromReferencePct"], 25)
        self.assertIsNone(row["netRealizedUSDT"])

    def test_late_valid_book_reported_without_entry(self):
        at = T + 15*MINUTE + 100
        advance(self.state, [signal()], T + 15*MINUTE, fetch=feed(at), current=lambda: at)
        row = self.state["decisions"][str(T)]
        self.assertEqual(row["firstExecutableQuote"]["at"], at)
        self.assertEqual(row["reason"], "outside_entry_window")
        self.assertEqual(self.state["positions"], {})
        self.assertIsNone(reference_close(dict(exchange="okx", symbol="ALGO-USDT", quote="USDT",
                                               bars=[[T, 1, 1, 1]]), "ALGO-USDT", T))

    def test_trailing_stop(self):
        self.step(T, [signal()])
        self.step(T+MINUTE, [], bid="1.20")
        self.step(T+2*MINUTE, [], bid="1.09")
        self.assertGreater(Fraction(self.state["closed"][0]["netPnlUSDT"]), 0)

    def test_expired_signal_and_cost_gate(self):
        self.step(T+16*MINUTE, [signal()])
        self.assertEqual(self.state["decisions"][str(T)]["reason"], "expired_before_check")
        self.step(T+17*MINUTE, [signal(T+17*MINUTE)], bid="0.90")
        self.assertEqual(self.state["decisions"][str(T+17*MINUTE)]["reason"],
                         "round_trip_cost_above_one_percent")
