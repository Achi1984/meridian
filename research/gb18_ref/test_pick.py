import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pick import choose  # noqa: E402


class ChooseTest(unittest.TestCase):
    def test_smallest_excess(self):
        rows = [("A", 0.01, 0.02, 0.00), ("B", -0.02, 0.01, 0.01), ("C", 0.0, 0.0, 0.0)]
        self.assertEqual(choose(rows), "B")

    def test_uses_benchmark_mean(self):
        # roh ist A kleiner, nach Abzug des Benchmarks B
        rows = [("A", 0.00, -0.04, -0.04), ("B", 0.01, 0.04, 0.04)]
        self.assertEqual(choose(rows), "B")

    def test_tie_alphabetical(self):
        rows = [("Z", 0.0, 0.0, 0.0), ("M", 0.0, 0.0, 0.0), ("B", 0.1, 0.0, 0.0)]
        self.assertEqual(choose(rows), "M")

    def test_empty(self):
        with self.assertRaises(ValueError):
            choose([])

    def test_nonfinite(self):
        with self.assertRaises(ValueError):
            choose([("A", float("nan"), 0.0, 0.0)])

    def test_rank_invariance_common_benchmarks(self):
        coins = [("A", 0.013), ("B", -0.007), ("C", 0.002), ("D", -0.021)]
        base = choose([(s, c, 0.0, 0.0) for s, c in coins])
        for btc, eth in [(0.05, -0.03), (-0.1, -0.2), (0.3, 0.3)]:
            self.assertEqual(choose([(s, c, btc, eth) for s, c in coins]), base)
        self.assertEqual(base, "D")

    def test_invariance_tie(self):
        rows = [("B", 0.01), ("A", 0.01)]
        for btc, eth in [(0.0, 0.0), (0.04, 0.02)]:
            self.assertEqual(choose([(s, c, btc, eth) for s, c in rows]), "A")


if __name__ == "__main__":
    unittest.main()
