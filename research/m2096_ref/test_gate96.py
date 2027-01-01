import math
import unittest

from gate96 import allow


class AllowTests(unittest.TestCase):
    def test_allows_three_positive_peers_when_asset_beats_btc(self):
        self.assertTrue(allow([0.1, 0.2, 0.3, 0, -0.1], 0.05, 0.04))

    def test_requires_three_strictly_positive_peers(self):
        self.assertFalse(allow([0.1, 0.2, 0, 0, -0.1], 0.05, 0.04))

    def test_requires_asset_to_beat_btc(self):
        peers = [0.1, 0.2, 0.3, 0, -0.1]
        self.assertFalse(allow(peers, 0.04, 0.04))
        self.assertFalse(allow(peers, 0.03, 0.04))

    def test_rejects_wrong_peer_lengths_and_non_lists(self):
        for peers in ([0.1] * 4, [0.1] * 6, (0.1,) * 5, None):
            with self.subTest(peers=peers):
                self.assertFalse(allow(peers, 0.05, 0.04))

    def test_rejects_missing_and_non_finite_values(self):
        valid_peers = [0.1, 0.2, 0.3, 0, -0.1]
        invalid_values = (None, math.nan, math.inf, -math.inf)

        for value in invalid_values:
            with self.subTest(value=value):
                peers = valid_peers.copy()
                peers[0] = value
                self.assertFalse(allow(peers, 0.05, 0.04))
                self.assertFalse(allow(valid_peers, value, 0.04))
                self.assertFalse(allow(valid_peers, 0.05, value))

    def test_rejects_missing_arguments_and_non_numeric_values(self):
        valid_peers = [0.1, 0.2, 0.3, 0, -0.1]
        self.assertFalse(allow())
        self.assertFalse(allow(valid_peers, 0.05))
        self.assertFalse(allow(valid_peers, "0.05", 0.04))
        self.assertFalse(allow([True, 0.2, 0.3, 0, -0.1], 0.05, 0.04))


if __name__ == "__main__":
    unittest.main()
