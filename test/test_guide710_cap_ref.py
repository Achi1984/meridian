from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "research/guide710-claude"))
from cap_ref import allocate


class CapRefTest(unittest.TestCase):
    def test_empty(self):
        self.assertEqual(allocate([], 1), [])

    def test_same_coin_skipped_while_active(self):
        ev = [(0, 10, "WLD", 1), (5, 8, "WLD", 1), (6, 9, "SOL", 1)]
        self.assertEqual(allocate(ev, 10), [0, 2])

    def test_release_at_end_equals_start(self):
        ev = [(0, 10, "WLD", 1), (10, 20, "WLD", 1)]
        self.assertEqual(allocate(ev, 10), [0, 1])

    def test_cap_skips_entirely_no_partial(self):
        ev = [(0, 10, "WLD", 6), (1, 5, "SOL", 5)]
        self.assertEqual(allocate(ev, 10), [0])

    def test_cap_exact_allowed(self):
        self.assertEqual(allocate([(0, 10, "WLD", 6), (1, 5, "SOL", 4)], 10), [0, 1])

    def test_capacity_freed_after_end(self):
        ev = [(0, 5, "WLD", 6), (5, 9, "SOL", 6)]
        self.assertEqual(allocate(ev, 10), [0, 1])

    def test_skipped_does_not_occupy(self):
        ev = [(0, 10, "WLD", 6), (1, 20, "SOL", 6), (2, 9, "SOL", 4)]
        self.assertEqual(allocate(ev, 10), [0, 2])


if __name__ == "__main__":
    unittest.main()
