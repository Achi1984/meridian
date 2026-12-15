"""Historical WLD acquisition verifies the full paper window and marks."""
import hashlib
import json
import unittest
from unittest.mock import patch

import wld_gate_run as feed


def market_source(endpoint, **query):
    assert query["instId"] == feed.SYMBOL
    if endpoint == "market/history-candles":
        assert query["bar"] == "30m"
        last = query["after"] - feed.HALF_HOUR
        return [[str(last - i * feed.HALF_HOUR), "2", "2", "2", "2", "8", "17", "34", "1"]
                for i in range(100)]
    if endpoint == "public/funding-rate-history":
        last = (query["after"] - 1) // feed.EIGHT_HOURS * feed.EIGHT_HOURS
        return [{"instId": feed.SYMBOL, "fundingTime": str(last - i * feed.EIGHT_HOURS),
                 "realizedRate": "0.001"} for i in range(100)]
    assert endpoint == "market/history-mark-price-candles"
    assert query["bar"] == "1m"
    return [[str(query["after"] - 60_000), "2", "2", "2", "2", "1"]]


class WldInputs(unittest.TestCase):
    def test_complete_replay_uses_base_volume_and_no_terminal_settlement(self):
        with patch("xrp_confirmation_forward.read", side_effect=market_source), \
                patch.object(feed, "read", side_effect=market_source), patch.object(feed.time, "sleep"):
            report, raw = feed.run()
        data = json.loads(raw)
        self.assertEqual(len(data["bars"]), 60 * 48 + 56)
        self.assertEqual(data["bars"][0][-1], 17)
        self.assertEqual(len(data["funding"]), 60 * 3)
        self.assertEqual(data["funding"][0], [feed.START, 0.001, 2.0])
        self.assertLess(data["funding"][-1][0], feed.END)
        self.assertEqual(hashlib.sha256(raw).hexdigest(), report["market_data"]["inputs_sha256"])
        self.assertEqual(report["accounts"]["baseline"]["net"], 0)
        self.assertIn("Winners removed", feed.summary(report))

    def test_missing_bar_is_an_error(self):
        with patch.object(feed, "history", return_value=[]):
            with self.assertRaisesRegex(ValueError, "Missing completed"):
                feed.completed_bars(feed.START, feed.START + feed.HALF_HOUR)

    def test_missing_terminal_anchor_is_an_error(self):
        with patch.object(feed, "history", return_value=[]):
            with self.assertRaisesRegex(ValueError, "Missing realized funding rate"):
                feed.realized_funding(feed.END, feed.END)

    def test_missing_confirmed_mark_is_an_error(self):
        with patch("xrp_confirmation_forward.read", side_effect=market_source), \
                patch.object(feed, "read", return_value=[]):
            with self.assertRaisesRegex(ValueError, "Missing completed opening mark"):
                feed.realized_funding(feed.START, feed.START + feed.EIGHT_HOURS)


if __name__ == "__main__":
    unittest.main()
