import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from reference import overlap  # noqa: E402


class OverlapTest(unittest.TestCase):
    def test_basic(self):
        self.assertEqual(overlap([(0, 10)], [(5, 20)]), 5)

    def test_touching_is_zero(self):
        self.assertEqual(overlap([(0, 5)], [(5, 9)]), 0)

    def test_same_instant_single_ms(self):
        self.assertEqual(overlap([(0, 6)], [(5, 9)]), 1)

    def test_no_double_count_within_list(self):
        self.assertEqual(overlap([(0, 10), (5, 15), (5, 15)], [(0, 100)]), 15)

    def test_adjacent_merge_no_gap(self):
        self.assertEqual(overlap([(0, 5), (5, 9)], [(0, 9)]), 9)

    def test_gap_respected(self):
        self.assertEqual(overlap([(0, 5), (6, 9)], [(0, 9)]), 8)

    def test_containment_and_many(self):
        a = [(0, 100), (200, 300)]
        b = [(10, 20), (30, 40), (250, 400), (90, 210)]
        self.assertEqual(overlap(a, b), 10 + 10 + 50 + 10 + 10)

    def test_missing_data_is_zero(self):
        self.assertEqual(overlap([], [(0, 5)]), 0)
        self.assertEqual(overlap([], []), 0)

    def test_symmetric_and_order_independent(self):
        a = [(7, 12), (0, 4), (3, 8)]
        b = [(1, 2), (10, 30)]
        self.assertEqual(overlap(a, b), overlap(b, a))
        self.assertEqual(overlap(a, b), 1 + 2)

    def test_negative_and_large(self):
        self.assertEqual(overlap([(-10, 10)], [(-5, 2**62)]), 15)

    def test_result_is_int(self):
        self.assertIs(type(overlap([(0, 3)], [(1, 2)])), int)

    def test_inputs_not_mutated(self):
        a = [(5, 9), (0, 6)]
        overlap(a, a)
        self.assertEqual(a, [(5, 9), (0, 6)])

    def test_invalid(self):
        bad = [
            [(5, 5)], [(6, 5)], [(1.0, 2)], [(True, 2)], [("0", 2)],
            [(1, 2, 3)], [(1,)], [5], [None],
        ]
        for b in bad:
            with self.subTest(b=b):
                with self.assertRaises(ValueError):
                    overlap(b, [(0, 10)])
                with self.assertRaises(ValueError):
                    overlap([(0, 10)], b)


if __name__ == "__main__":
    unittest.main()
