import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from neutral_ref import entries


class Tests(unittest.TestCase):
    def test_empty(self):
        self.assertEqual(entries([]), [])


    def test_same_side_overlap_skipped(self):
        self.assertEqual(entries([(1, 1, True, 5), (3, 1, True, 8)]), [1])


    def test_equality_skips(self):
        self.assertEqual(entries([(1, 1, True, 5), (5, 1, True, 9)]), [1])


    def test_after_end_reenters(self):
        self.assertEqual(entries([(1, 1, True, 5), (6, 1, True, 9)]), [1, 6])


    def test_non_neutral_never_enters(self):
        self.assertEqual(entries([(1, 1, False, 5)]), [])


    def test_opposite_non_neutral_closes_position(self):
        # Short bei 3 (nicht neutral) beendet Long; danach darf Long bei 4 neu einsteigen.
        self.assertEqual(entries([(1, 1, True, 9), (3, -1, False, 6), (4, 1, True, 9)]), [1, 4])


    def test_opposite_neutral_enters(self):
        self.assertEqual(entries([(1, 1, True, 9), (3, -1, True, 6)]), [1, 3])


    def test_same_side_non_neutral_keeps_position(self):
        self.assertEqual(entries([(1, 1, True, 9), (3, 1, False, 4), (5, 1, True, 9)]), [1])


    def test_opposite_after_expiry_no_effect(self):
        self.assertEqual(entries([(1, 1, True, 2), (3, -1, False, 4), (4, -1, True, 6)]), [1, 4])


if __name__ == "__main__":
    unittest.main()
