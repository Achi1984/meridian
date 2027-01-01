import unittest

from breadth_ref import confirm


class ConfirmTests(unittest.TestCase):
    def test_strict_btc_and_asset_thresholds(self):
        cases = [
            (-0.04, -0.03, True),
            (-0.04, -0.02, False),
            (-0.04, -0.019, False),
            (-0.03, -0.03, False),
            (-0.02, -0.03, False),
        ]
        for asset, btc, expected in cases:
            with self.subTest(asset=asset, btc=btc):
                self.assertIs(confirm(asset, btc, [-0.01]), expected)

    def test_strict_negative_peer_majority(self):
        cases = [
            ([], False),
            ([-0.01], True),
            ([0.0], False),
            ([-0.01, 0.01], False),
            ([-0.01, -0.02, 0.0, 0.01], False),
            ([-0.01, -0.02, 0.0], True),
            ([-0.01, 0.0, 0.01], False),
        ]
        for peers, expected in cases:
            with self.subTest(peers=peers):
                self.assertIs(confirm(-0.04, -0.03, peers), expected)
