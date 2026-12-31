import unittest


def synthetic_fill(side, quote, quantity):
    if side == "buy":
        price, available = quote["ask"], quote["ask_size"]
    elif side == "sell":
        price, available = quote["bid"], quote["bid_size"]
    else:
        raise ValueError("side must be buy or sell")
    if quantity > available:
        raise ValueError("insufficient displayed size")
    return price


class QuoteSideTests(unittest.TestCase):
    def setUp(self):
        self.quote = {
            "bid": 99.90,
            "bid_size": 2.0,
            "ask": 100.10,
            "ask_size": 1.5,
            "exchange_ms": 1_000,
            "received_ms": 1_007,
        }

    def test_buy_takes_ask_and_ask_size(self):
        self.assertEqual(synthetic_fill("buy", self.quote, 1.0), 100.10)

    def test_sell_hits_bid_and_bid_size(self):
        self.assertEqual(synthetic_fill("sell", self.quote, 1.5), 99.90)

    def test_fill_rejects_insufficient_size_on_correct_side(self):
        with self.assertRaisesRegex(ValueError, "insufficient displayed size"):
            synthetic_fill("buy", self.quote, 1.6)


if __name__ == "__main__":
    unittest.main()
