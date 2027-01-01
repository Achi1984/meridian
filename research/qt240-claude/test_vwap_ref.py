import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from vwap_ref import net  # noqa: E402


class NetTest(unittest.TestCase):
    def test_flat_book_only_fees(self):
        r = net([(100, 100)], [(100, 100)])
        self.assertAlmostEqual(r, -0.002)

    def test_multi_level(self):
        asks = [(100, 5), (110, 10)]   # 500 + 500 -> 5 + 500/110
        bids = [(100, 4), (90, 10)]
        qty = 5 + 500 / 110
        proceeds = 400 + (qty - 4) * 90
        exp = (proceeds - 1000 - 1 - proceeds * 0.001) / 1000
        self.assertAlmostEqual(net(asks, bids), exp)

    def test_zero_fee(self):
        self.assertAlmostEqual(net([(100, 10)], [(101, 10)], fee_bp=0), 0.01)

    def test_insufficient_ask_depth(self):
        self.assertIsNone(net([(100, 5)], [(100, 100)]))

    def test_insufficient_bid_depth(self):
        self.assertIsNone(net([(100, 100)], [(100, 5)]))

    def test_exact_depth(self):
        self.assertAlmostEqual(net([(100, 10)], [(100, 10)], fee_bp=0), 0.0)

    def test_empty_and_bad_notional(self):
        self.assertIsNone(net([], []))
        self.assertIsNone(net([(100, 10)], [(100, 10)], notional=0))


if __name__ == "__main__":
    unittest.main()
