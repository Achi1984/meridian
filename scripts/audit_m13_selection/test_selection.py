import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from selection import select  # noqa: E402

NAN = float("nan")


def R(coin, depth=1, oi=1, f=1):
    return {"coin": coin, "depth": depth, "oi": oi, "fundingBP": f}


class T(unittest.TestCase):
    def test_alpha_without_rank(self):
        self.assertEqual(select([R("B"), R("A"), R("C")], False, False), ["A", "B", "C"])

    def test_empty(self):
        self.assertEqual(select([], True, True), [])

    def test_rank_order_and_ties(self):
        rows = [R("B", 5), R("A", 5), R("C", 9), R("Z", 0), R("Y", -1), R("X", None), R("W", NAN)]
        self.assertEqual(select(rows, True, False), ["C", "A", "B", "W", "X", "Y", "Z"])

    def test_depth_zero_boundary(self):
        self.assertEqual(select([R("A", 0), R("B", 1e-12)], True, False), ["B", "A"])

    def test_guard_missing(self):
        rows = [R("A", oi=None), R("B", f=None), R("C", oi=NAN), R("D", f=NAN), R("E")]
        self.assertEqual(select(rows, False, True), ["E"])
        self.assertEqual(len(select(rows, False, False)), 5)

    def test_guard_missing_keys(self):
        self.assertEqual(select([{"coin": "A", "depth": 1}], False, True), [])

    def test_guard_zero_boundaries(self):
        rows = [R("A", oi=0, f=-5), R("B", oi=1, f=0), R("C", oi=1, f=-0.1),
                R("D", oi=0, f=0), R("E", oi=-1, f=-1)]
        self.assertEqual(select(rows, False, True), ["A", "B", "D", "E"])

    def test_guard_and_rank(self):
        rows = [R("A", 1, 1, -1), R("B", 2), R("C", 3)]
        self.assertEqual(select(rows, True, True), ["C", "B"])

    def test_nan_depth_without_rank_kept(self):
        self.assertEqual(select([R("B", NAN), R("A", None)], False, False), ["A", "B"])

    def test_no_limit(self):
        rows = [R("C%03d" % i, i) for i in range(500)]
        self.assertEqual(len(select(rows, True, True)), 500)


if __name__ == "__main__":
    unittest.main()
