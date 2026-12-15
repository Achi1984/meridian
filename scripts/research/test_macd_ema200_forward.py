"""BTC feed regression checks using completed synthetic 15m candles."""
import unittest
from unittest.mock import patch

import macd_ema200_forward as feed

DAY = 96 * feed.STEP


def source(endpoint, **query):
    assert query["instId"] == "BTC-USDT-SWAP", query
    assert endpoint == "market/history-candles" and query["bar"] == "15m", endpoint
    end = query["after"]
    return [[str(end - i * feed.STEP), "100", "100", "100", "100", "0", "0", "0", "1"]
            for i in range(1, 101)]


class ForwardFeed(unittest.TestCase):
    def test_seed_uses_completed_btc_data_and_no_signal_is_backdated(self):
        now = 15 * DAY + 2 * feed.STEP + 500
        times = iter((now, now + 2500))
        with patch("xrp_confirmation_forward.read", side_effect=source) as calls:
            state = feed.run(None, clock=lambda: next(times))
        self.assertGreaterEqual(calls.call_count, 8)
        self.assertEqual(state["events"], {})
        self.assertIn("Missed winners: 0", feed.summary(state))
        self.assertEqual(state["comparison"]["realized_net_delta"], 0)
        self.assertEqual(state["instrument"], "BTC-USDT-SWAP")
        self.assertEqual(state["start_ms"], 15 * DAY + 3 * feed.STEP)
        self.assertEqual(state["next_ms"], 15 * DAY + 2 * feed.STEP)
        self.assertEqual(state["observed_ms"], now + 2500)
        self.assertIs(feed.run(state, clock=lambda: now + 3000), state)

    def test_rejects_missing_or_unconfirmed_candle(self):
        now = 15 * DAY
        def incomplete(*args, **kwargs):
            rows = source(*args, **kwargs)
            rows[0][-1] = "0"
            return rows
        with patch("xrp_confirmation_forward.read", side_effect=incomplete):
            with self.assertRaisesRegex(ValueError, "Missing completed BTC"):
                feed.run(None, clock=lambda: now)

    def test_funding_source_includes_btc_mark_and_realized_rate(self):
        start = 16 * DAY
        def funding(endpoint, **query):
            self.assertEqual(query["instId"], "BTC-USDT-SWAP")
            if endpoint == "public/funding-rate":
                return [{"fundingTime": str(start + 8 * 3_600_000)}]
            if endpoint == "public/funding-rate-history":
                return [{"fundingTime": str(start - idx * 8 * 3_600_000),
                         "realizedRate": "0.001"} for idx in range(2)]
            self.assertEqual(endpoint, "market/history-mark-price-candles")
            return [[str(start), "101", "110", "100", "108", "1"]]
        with patch("xrp_confirmation_forward.read", side_effect=funding):
            events, _ = feed.settled_funding(start, start + feed.STEP, [], symbol=feed.SYMBOL)
        self.assertEqual(events, {start: (0.001, 101.0)})


if __name__ == "__main__":
    unittest.main()
