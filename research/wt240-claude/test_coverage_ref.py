import itertools
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from coverage_ref import complete  # noqa: E402


class CoverageTest(unittest.TestCase):
    def test_basic(self):
        self.assertTrue(complete(0, 10, [(0, 10)]))
        self.assertTrue(complete(0, 10, [(-5, 20)]))
        self.assertFalse(complete(0, 10, []))
        self.assertFalse(complete(0, 10, [(0, 9)]))
        self.assertFalse(complete(0, 10, [(1, 10)]))

    def test_adjacent_and_overlap_unsorted(self):
        self.assertTrue(complete(0, 10, [(5, 10), (0, 5)]))
        self.assertTrue(complete(0, 10, [(4, 10), (0, 6), (2, 3)]))

    def test_gap(self):
        self.assertFalse(complete(0, 10, [(0, 4), (5, 10)]))
        self.assertFalse(complete(0, 10, [(0, 4), (4, 5), (6, 10)]))

    def test_outside_spans_ignored(self):
        self.assertFalse(complete(5, 10, [(0, 5), (10, 20)]))
        self.assertTrue(complete(5, 10, [(0, 6), (6, 10), (10, 20)]))

    def test_exhaustive_small(self):
        ivs = [(a, b) for a in range(-1, 6) for b in range(a + 1, 7)]
        for n in range(0, 4):
            for spans in itertools.combinations(ivs, n):
                covered = set()
                for a, b in spans:
                    covered.update(range(a, b))
                expect = all(t in covered for t in range(0, 5))
                self.assertEqual(complete(0, 5, list(reversed(spans))), expect, spans)

    def test_input_not_mutated(self):
        spans = [(5, 10), (0, 5)]
        complete(0, 10, spans)
        self.assertEqual(spans, [(5, 10), (0, 5)])


if __name__ == "__main__":
    unittest.main()
