"""Offline checks for exchange-time bucketing and fail-closed data quality."""

import asyncio
import unittest
from unittest.mock import patch

if __package__:
    from . import feed
    from .feed import CONTRACT, FeedError, Seconds
else:
    import feed
    from feed import CONTRACT, FeedError, Seconds


def book(ts, mid=100):
    return {
        "ts": str(ts),
        "bids": [[mid - i, 2] for i in range(1, 6)],
        "asks": [[mid + i, 3] for i in range(1, 6)],
    }


def prepared():
    seconds = Seconds(1000)
    for symbol in CONTRACT:
        seconds.add(symbol, "books5", book(1000800))
        seconds.add(
            symbol,
            "funding-rate",
            {"ts": "999950", "fundingRate": "-.0001", "fundingTime": "1200000"},
        )
    return seconds


class FeedTest(unittest.TestCase):
    def test_seconds_and_base_units(self):
        seconds = prepared()
        for symbol in CONTRACT:
            trade = {
                "ts": "1000999",
                "sz": "4",
                "side": "sell",
                "tradeId": "123",
                "count": "3",
            }
            seconds.add(symbol, "trades", trade)
            seconds.add(symbol, "trades", trade)
            seconds.add(
                symbol, "trades", dict(trade, ts="1001000", tradeId="124", side="buy")
            )
            seconds.add(symbol, "books5", book(1001900, 200))
        first = seconds.close()
        self.assertEqual([x["symbol"] for x in first], ["BTC", "ETH", "SOL"])
        for x, m in zip(first, [0.01, 0.1, 1.0]):
            self.assertIsNone(x["sellLow"])
            self.assertIsNone(x["buyHigh"])
            self.assertEqual(
                (x["ts"], x["bids"][0], x["asks"][0]), (1001, [99, 2 * m], [101, 3 * m])
            )
            self.assertEqual(
                (x["buy"], x["sell"], x["funding_ts"], x["rate"]),
                (0, 4 * m, 1200, -0.0001),
            )
        second = seconds.close()
        self.assertEqual(second[0]["buy"], 0.04)
        self.assertEqual(second[0]["sell"], 0)
        self.assertEqual(second[0]["bids"][0][0], 199)

    def test_extreme_prints_sum_only_deduplicated_size_at_that_price(self):
        seconds = prepared()
        for symbol in CONTRACT:
            for side, sign in (("buy", 1), ("sell", -1)):
                for i, (offset, size) in enumerate(((1, 30), (3, 5), (2, 60), (3, 2))):
                    trade = dict(ts=1000990-i, px=str(100+sign*offset), side=side,
                                 sz=str(size), tradeId=f"{side}{i}", count="4")
                    seconds.add(symbol, "trades", trade)
                    seconds.add(symbol, "trades", trade)
            seconds.add(symbol, "books5", book(1000955))
            seconds.add(symbol, "books5", book(1000900))
        for e in seconds.close():
            self.assertEqual(e["bookMs"], 1000955)
            for field, price in (("buyHigh", 103), ("sellLow", 97)):
                self.assertEqual(e[field][0], price)
                self.assertAlmostEqual(e[field][1], 7*CONTRACT[e["symbol"]])

    def test_extreme_prints_are_confined_to_one_complete_bucket(self):
        seconds = prepared()
        seconds.add("BTC", "trades", dict(ts=1000999, px=96, sz=1, side="sell", tradeId="a"))
        seconds.add("BTC", "trades", dict(ts=1001000, px=97, sz=3, side="sell", tradeId="b"))
        for s in CONTRACT:
            seconds.add(s, "books5", book(1001900))
        self.assertEqual(seconds.close()[0]["sellLow"], [96, .01])
        for s in CONTRACT:
            seconds.add(s, "books5", book(1002900))
        self.assertEqual(seconds.close()[0]["sellLow"], [97, .03])
        self.assertIsNone(seconds.close()[0]["sellLow"])
        for price in ("nan", "inf", "0", "-1"):
            with self.assertRaises(FeedError):
                prepared().add("SOL", "trades", dict(ts=1000999, px=price, sz=1,
                                                       side="sell", tradeId="c"))

    def test_gaps_and_late_data(self):
        seconds = prepared()
        seconds.close()
        with self.assertRaises(FeedError):
            seconds.add("BTC", "books5", book(1000980))
        with self.assertRaises(FeedError):
            seconds.close()

    def test_bad_depth(self):
        for value in (0, -1, "nan", "inf"):
            seconds = prepared()
            latest = book(1000900)
            latest["asks"][0][1] = value
            seconds.add("SOL", "books5", latest)
            with self.assertRaises(FeedError):
                seconds.close()

    def test_stale_book_and_crossed_market(self):
        seconds = prepared()
        seconds.books.pop((1001, "ETH"))
        seconds.add("ETH", "books5", book(1000100))
        with self.assertRaises(FeedError):
            seconds.close()
        latest = book(1000900)
        latest["bids"][0][0] = 101
        seconds = prepared()
        seconds.add("BTC", "books5", latest)
        with self.assertRaises(FeedError):
            seconds.close()

    def test_no_future_funding_leakage(self):
        seconds = prepared()
        seconds.add(
            "BTC",
            "funding-rate",
            {"ts": "1001100", "fundingRate": ".02", "fundingTime": "1400000"},
        )
        self.assertEqual(seconds.close()[0]["rate"], -0.0001)
        for symbol in CONTRACT:
            seconds.add(symbol, "books5", book(1001900))
        self.assertEqual(seconds.close()[0]["rate"], 0.02)

    def test_stale_or_settling_funding(self):
        for stamp, when in [(800000, 1200), (999900, 1001)]:
            seconds = prepared()
            seconds.funding["BTC"] = (stamp, when, 0.0)
            with self.assertRaises(FeedError):
                seconds.close()

    def test_skip_missing_symbol_without_mixing_flow_or_pending_funding(self):
        seconds = prepared()
        del seconds.books[1001, "SOL"]
        seconds.receive("BTC", "trades", dict(ts=1000800, sz=5, side="buy", tradeId="a"))
        seconds.receive("ETH", "trades", dict(ts=1001002, sz=2, side="sell", tradeId="b"))
        for sym in CONTRACT:
            seconds.receive(sym, "books5", book(1001300, 115))
        seconds.receive(
            "ETH", "funding-rate", dict(ts=1001100, fundingRate=".01", fundingTime=1200000)
        )
        with self.assertLogs(feed.__name__) as logs:
            self.assertEqual(seconds.close_or_skip(), [])
            seconds.receive("SOL", "books5", book(1000999))
            fresh = seconds.close_or_skip()
        self.assertIn("SOL stale or absent depth", logs.output[0])
        self.assertIn("resumed at 1002", logs.output[1])
        self.assertEqual([x["ts"] for x in fresh], [1002] * 3)
        self.assertEqual([x["bids"][0][0] for x in fresh], [114] * 3)
        self.assertEqual((fresh[0]["buy"], fresh[1]["sell"]), (0, 0.2))
        self.assertEqual(fresh[1]["rate"], 0.01)
        self.assertFalse(seconds.ids or seconds.books or seconds.flow)
        self.assertEqual(seconds.skips, 0)

    def test_late_duplicates_and_superseded_snapshots_are_harmless(self):
        seconds = prepared()
        trade = dict(ts=1000800, sz=4, side="buy", tradeId="a")
        seconds.receive("BTC", "trades", trade)
        self.assertEqual(seconds.close_or_skip()[0]["buy"], 0.04)
        seconds.receive("BTC", "trades", trade)
        seconds.receive("BTC", "books5", book(1000700, 125))
        for sym in CONTRACT:
            seconds.receive(sym, "books5", book(1001300, 114))
        fresh = seconds.close_or_skip()
        self.assertEqual(fresh[0]["buy"], 0)
        self.assertEqual(fresh[0]["bids"][0][0], 113)

    def test_unseen_late_trade_or_newer_snapshot_breaks_continuity(self):
        for channel, row in (
            ("trades", dict(ts=1000900, sz=5, side="sell", tradeId="UNTRUSTED")),
            ("books5", book(1000900, 125)),
        ):
            seconds = prepared()
            seconds.close()
            seconds.receive("BTC", channel, row)
            for sym in CONTRACT:
                seconds.receive(sym, "books5", book(1001300))
                seconds.receive(sym, "books5", book(1002300))
            with self.assertLogs(feed.__name__) as logs:
                self.assertEqual(seconds.close_or_skip(), [])
                fresh = seconds.close_or_skip()
            self.assertIn(f"BTC late {channel}", logs.output[0])
            self.assertNotIn("UNTRUSTED", str(logs.output))
            self.assertEqual((fresh[0]["ts"], fresh[0]["sell"]), (1003, 0))

    def test_book_must_follow_previous_delivery_until_gap(self):
        for offset in (-1, 0, 1):
            seconds = prepared()
            seconds.close_or_skip()
            seconds.delivered_ms = 1001450
            for sym in CONTRACT:
                stamp = 1001450 + offset if sym == "ETH" else 1001700
                seconds.receive(sym, "books5", book(stamp))
            if offset > 0:
                self.assertEqual(len(seconds.close_or_skip()), 3)
                continue
            with self.assertLogs(feed.__name__) as logs:
                self.assertEqual(seconds.close_or_skip(), [])
                self.assertIsNone(seconds.delivered_ms)
                for sym in CONTRACT:
                    seconds.receive(sym, "books5", book(1002300))
                self.assertEqual(seconds.close_or_skip()[0]["ts"], 1003)
            self.assertIn("ETH depth predates previous delivery", logs.output[0])

    def test_isolated_consumer_lag_keeps_socket_but_not_stale_tick(self):
        seconds = prepared()
        for sym in CONTRACT:
            seconds.receive(sym, "books5", book(1001500))
        with self.assertLogs(feed.__name__):
            self.assertEqual(seconds.close_or_skip(lag=0.51), [])
            self.assertEqual(seconds.close_or_skip(lag=0.1)[0]["ts"], 1002)
        with self.assertRaisesRegex(FeedError, "consumer lag"):
            seconds.close_or_skip(lag=1.1)

    def test_repeated_loss_or_invalid_book_requires_reconnect(self):
        seconds = Seconds(1000)
        with self.assertLogs(feed.__name__):
            for _ in range(feed.MAX_SKIPS):
                self.assertEqual(seconds.close_or_skip(), [])
            with self.assertRaisesRegex(FeedError, "repeated incomplete"):
                seconds.close_or_skip()
        seconds = prepared()
        crossed = book(1000900)
        crossed["bids"][0][0] = 102
        seconds.receive("ETH", "books5", crossed)
        with self.assertRaisesRegex(FeedError, "crossed"):
            seconds.close_or_skip()

    def test_funding_never_uses_future_or_regressing_updates(self):
        seconds = prepared()
        for t in (1001220, 1001100):
            seconds.receive(
                "SOL", "funding-rate", dict(ts=t, fundingTime=1200000, fundingRate=t / 1e7)
            )
        with self.assertRaisesRegex(FeedError, "future funding"):
            seconds.receive(
                "SOL", "funding-rate", dict(ts=1002010, fundingTime=1200000, fundingRate=0)
            )
        self.assertEqual(seconds.close()[2]["rate"], -0.0001)
        for sym in CONTRACT:
            seconds.receive(sym, "books5", book(1001300))
        self.assertEqual(seconds.close()[2]["rate"], 1001220 / 1e7)

    def test_bad_frame_becomes_retryable_error_without_raw_payload(self):
        async def malformed():
            yield "ok"
            raise KeyError("private data")

        async def run():
            async for _ in feed.stream():
                pass

        with patch.object(feed, "_stream", malformed):
            with self.assertRaisesRegex(FeedError, "^malformed feed frame$"):
                asyncio.run(run())


if __name__ == "__main__":
    unittest.main()
