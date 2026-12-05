import unittest

from hyperliquid_mm_followup import followup, LIFETIME_MS

START = 1_800_000_000_000
END = START + LIFETIME_MS


def trade(at, side="A", px="98", tid=2):
    return dict(coin="HYPE", time=at, side=side, px=px, sz="1", tid=tid)


class TradeThroughTest(unittest.TestCase):
    def setUp(self):
        self.prev = dict(coin="HYPE", publishedAt=START, status="observed", bid=99, ask=101,
                         gate="bid", scenarios=[dict(q=0, modelBid=99, modelAsk=101,
                                                     bid=None, ask=101)])
        self.book = dict(coin="HYPE", time=END+100, levels=[[{"px":"100"}], [{"px":"102"}]])

    def run_window(self, trades, **kwargs):
        return followup(self.prev, trades, self.book, END + 100, **kwargs)

    def test_strict_price_and_time_and_common_tape(self):
        trades = [trade(START, tid=0), trade(START+10, px="99", tid=1),
                  trade(START+11, px="98"), trade(END, side="B", px="102", tid=3)]
        result = self.run_window(trades + [trades[2]], continuous=True)
        self.assertEqual(result["coverage"], "bracketed")
        self.assertEqual(result["inWindowPrints"], 2)
        self.assertEqual(result["symmetric"]["bid"]["observedTradeId"], 2)
        self.assertGreater(result["symmetric"]["bid"]["signedMidVsQuoteBps"], 0)
        self.assertEqual(result["gated"]["bid"]["status"], "withdrawn")
        self.assertEqual(result["gated"]["ask"]["status"], "no_through_observed")

    def test_partial_tape_can_only_prove_positive_crossing(self):
        result = self.run_window([trade(START+10, side="B", px="102")], continuous=False)
        self.assertEqual(result["symmetric"]["bid"]["status"], "unknown")
        self.assertEqual(result["gated"]["ask"]["status"], "through_observed")
        self.assertLessEqual(result["gated"]["ask"]["signedMidVsQuoteBps"], 0)
        self.assertEqual(self.run_window([trade(START-10),trade(END+1,tid=3)],
                                        continuous=False)["coverage"], "unknown")

    def test_conflicting_trade_id_does_not_prove_through(self):
        result = self.run_window([trade(START-1,tid=0),trade(START+1), trade(START+1,px="101"),
                                  trade(START+1), trade(END+1,tid=3)])
        self.assertEqual(result["coverage"], "unknown")
        self.assertEqual(result["symmetric"]["bid"]["status"], "unknown")

    def test_unknown_gate_and_stale_book(self):
        self.prev["gate"] = "unknown"
        self.book["time"] -= 10000
        result = self.run_window([trade(START+1)])
        self.assertEqual(result["gated"]["bid"]["status"], "unknown")
        self.assertNotIn("midAt", result["symmetric"]["bid"])
