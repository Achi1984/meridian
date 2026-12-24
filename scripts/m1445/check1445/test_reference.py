import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from reference import score  # noqa: E402


class ScoreTest(unittest.TestCase):
    def test_all_criteria(self):
        self.assertEqual(score(0.01, 0.05, 5, 10, 1_000_000), 4)

    def test_none(self):
        self.assertEqual(score(0.0, 0.0501, 4, 10, 999_999), 0)

    def test_btc_return_strictly_positive(self):
        self.assertEqual(score(0.0, 0.06, 0, 10, 0), 0)
        self.assertEqual(score(0.0001, 0.06, 0, 10, 0), 1)

    def test_volatility_boundary(self):
        self.assertEqual(score(-1, 0.05, 0, 10, 0), 1)
        self.assertEqual(score(-1, 0.0500001, 0, 10, 0), 0)

    def test_half_positive_boundary(self):
        self.assertEqual(score(-1, 1, 5, 10, 0), 1)
        self.assertEqual(score(-1, 1, 4, 10, 0), 0)
        self.assertEqual(score(-1, 1, 2, 5, 0), 0)
        self.assertEqual(score(-1, 1, 3, 5, 0), 1)

    def test_turnover_boundary(self):
        self.assertEqual(score(-1, 1, 0, 10, 1_000_000), 1)
        self.assertEqual(score(-1, 1, 0, 10, 999_999.99), 0)


if __name__ == "__main__":
    unittest.main()
