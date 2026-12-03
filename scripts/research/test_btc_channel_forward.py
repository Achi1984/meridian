import unittest

from btc_channel_forward import DAY, WINDOW, apply


class ChannelPaperTest(unittest.TestCase):
    def setUp(self):
        self.state = dict(start=DAY, cash=1000., closed=0, trades=[], openNet=0.)

    def tick(self, stamp, bid, ask, side=1):
        quote = dict(bid=bid, ask=ask, at=stamp, observedAt=stamp)
        apply(self.state, stamp//DAY*DAY, (side, 0, 2.), quote, stamp-1)

    def test_long_uses_ask_and_exits_at_observed_gap_bid(self):
        self.tick(DAY+10, 99., 100.)
        self.assertEqual(self.state["position"]["entry"], 100.)
        self.tick(DAY+20, 90., 91.)
        self.assertEqual(self.state["trades"][0]["exit"], 90.)
        self.assertLess(self.state["cash"], 995.)
        self.tick(DAY+20, 90., 91.)
        self.assertEqual(self.state["closed"], 1)
        self.assertNotIn("position", self.state)

    def test_short_uses_bid_and_charges_overnight_carry_once(self):
        self.tick(DAY+10, 100., 101., -1)
        self.assertEqual(self.state["position"]["entry"], 100.)
        self.tick(2*DAY+10, 95., 96., 0)
        carry = self.state["position"]["carry"]
        self.assertGreater(carry, 0.)
        self.tick(2*DAY+20, 95., 96., 0)
        self.assertEqual(self.state["position"]["carry"], carry)

    def test_late_signal_has_no_fill(self):
        self.tick(DAY+WINDOW, 99., 100.)
        self.assertNotIn("position", self.state)
        self.assertEqual(self.state["status"], "entry_window_missed")

    def test_archived_old_trade_closes_without_same_day_reversal(self):
        self.tick(DAY+10, 99., 100.)
        quote = dict(bid=90., ask=91., at=2*DAY+10, observedAt=2*DAY+10)
        apply(self.state, 2*DAY, (-1, 1, 2.), quote, 2*DAY+9, allow_entries=False)
        self.assertEqual(self.state["closed"], 1)
        self.assertNotIn("position", self.state)
