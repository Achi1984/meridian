import unittest

from reference import first_book_vwap


START = 1_000_000


def book(received_ms, *, bids=None, asks=None):
    return {
        "received_ms": received_ms,
        "bids": bids if bids is not None else [[99, 2], [98, 3]],
        "asks": asks if asks is not None else [[101, 2], [102, 3]],
    }


def quote(books, *, side="buy", quantity=3, received_at_ms=START):
    return first_book_vwap(
        books,
        received_at_ms=received_at_ms,
        side=side,
        quantity=quantity,
    )


class FirstBookVwapTests(unittest.TestCase):
    def test_inclusive_receipt_window_and_earliest_book(self):
        result = quote([
            book(START + 60_001),
            book(START + 60_000),
            book(START),
        ])
        self.assertEqual(result["status"], "quoted")
        self.assertEqual(result["received_ms"], START)
        self.assertEqual(
            quote([book(START + 60_000)])["status"],
            "quoted",
        )
        self.assertEqual(quote([book(START - 1)])["status"], "no_book")
        self.assertEqual(quote([book(START + 60_001)])["status"], "no_book")

    def test_thin_first_book_cannot_be_rescued(self):
        result = quote([
            book(START, asks=[[101, 1]]),
            book(START + 1, asks=[[100, 10]]),
        ], quantity=2)
        self.assertEqual(result["status"], "insufficient_depth")

    def test_buy_uses_asks_and_sell_uses_bids_at_full_size(self):
        buy = quote([book(START)], side="buy", quantity=3)
        self.assertEqual(buy["status"], "quoted")
        self.assertEqual(buy["side"], "buy")
        self.assertEqual(buy["quantity"], 3)
        self.assertAlmostEqual(buy["notional"], 304)
        self.assertAlmostEqual(buy["vwap"], 304 / 3)

        sell = quote([book(START)], side="sell", quantity=3)
        self.assertEqual(sell["status"], "quoted")
        self.assertEqual(sell["side"], "sell")
        self.assertAlmostEqual(sell["notional"], 296)
        self.assertAlmostEqual(sell["vwap"], 296 / 3)

    def test_invalid_or_crossed_first_book_blocks_later_books(self):
        bad_books = [
            book(START, bids=[[102, 2]], asks=[[101, 2]]),
            book(START, asks=[[101, 0]]),
            book(START, bids=[[99, 2], [100, 1]]),
            {"received_ms": START, "bids": [[99, 2]]},
        ]
        for bad in bad_books:
            with self.subTest(bad=bad):
                result = quote([bad, book(START + 1)])
                self.assertEqual(result["status"], "invalid_book")

    def test_bad_receipt_timestamp_fails_closed(self):
        self.assertEqual(quote([{"bids": [], "asks": []}])["status"], "invalid_book")

    def test_invalid_request_arguments_are_rejected(self):
        with self.assertRaises(ValueError):
            quote([book(START)], side="hold")
        with self.assertRaises(ValueError):
            quote([book(START)], quantity=True)
        with self.assertRaises(ValueError):
            quote([book(START)], received_at_ms=True)


if __name__ == "__main__":
    unittest.main()
