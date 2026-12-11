"""Regression tests for the XRP feed's checkpoint and missing-settlement handling."""
import unittest
from unittest.mock import patch

import xrp_confirmation_forward as feed

H = 3_600_000


class FeedTest(unittest.TestCase):
    def public_data(self, endpoint, **query):
        if endpoint == "public/funding-rate":
            return [{"fundingTime": str(8 * H)}]
        if endpoint == "public/funding-rate-history":
            return [{"fundingTime": "0", "realizedRate": "0.001"},
                    {"fundingTime": str(-8 * H), "realizedRate": "0.001"}]
        if endpoint == "market/history-candles":
            end = query["after"]
            return [[str(end - i * feed.HALF_HOUR), "2", "2", "2", "2", "0", "0", "0", "1"]
                    for i in range(1, 101)]
        raise AssertionError(endpoint)

    def test_promised_settlement_preserved_at_increment_boundary(self):
        with patch.object(feed, "read", self.public_data):
            events, expected = feed.settled_funding(3 * H, 4 * H, [4 * H])
            self.assertEqual(events, {})
            self.assertEqual(expected, [4 * H, 8 * H])
            with self.assertRaisesRegex(ValueError, "settlement missing"):
                feed.settled_funding(4 * H, 4 * H + feed.HALF_HOUR, expected)

    def test_activation_warms_up_without_historical_trades(self):
        now = 3 * H + 100
        with patch.object(feed, "read", self.public_data):
            state = feed.run(None, now)
            self.assertEqual(state["start_ms"], 3 * H + feed.HALF_HOUR)
            self.assertEqual(state["next_ms"], 3 * H)
            self.assertEqual(state["events"], {})
            self.assertIs(feed.run(state, now), state)

    def test_candle_gap_fails_closed(self):
        with patch.object(feed, "read", return_value=[]):
            with self.assertRaises(KeyError):
                feed.run(None, 3 * H)


if __name__ == "__main__":
    unittest.main()
