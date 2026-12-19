"""Offline checks for exchange-time bucketing and fail-closed data quality."""

import unittest

if __package__:
    from .feed import CONTRACT, FeedError, Seconds
else:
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


if __name__ == "__main__":
    unittest.main()
