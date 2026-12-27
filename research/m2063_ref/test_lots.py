import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lots import allocate  # noqa: E402


class AllocateTest(unittest.TestCase):
    def test_within_limit(self):
        self.assertEqual(allocate(3, 4, 7), (3, 4))
        self.assertEqual(allocate(0, 0, 0), (0, 0))

    def test_proportional(self):
        self.assertEqual(allocate(10, 30, 8), (2, 6))

    def test_largest_remainder(self):
        self.assertEqual(allocate(5, 3, 4), (3, 1))  # 2.5 / 1.5, a zuerst
        self.assertEqual(allocate(1, 2, 2), (1, 1))  # 0.67 / 1.33
        self.assertEqual(allocate(2, 1, 2), (1, 1))

    def test_tie_a_first(self):
        self.assertEqual(allocate(1, 1, 1), (1, 0))

    def test_zero_side_and_limit(self):
        self.assertEqual(allocate(0, 9, 4), (0, 4))
        self.assertEqual(allocate(5, 5, 0), (0, 0))

    def test_big_ints_exact(self):
        a, b = 10**30 + 1, 10**30
        r = allocate(a, b, 10**29 + 1)
        self.assertEqual(sum(r), 10**29 + 1)

    def test_invariants(self):
        for a in range(8):
            for b in range(8):
                for lim in range(17):
                    x, y = allocate(a, b, lim)
                    self.assertEqual(x + y, min(lim, a + b))
                    self.assertTrue(0 <= x <= a and 0 <= y <= b)

    def test_invalid(self):
        with self.assertRaises(ValueError):
            allocate(-1, 1, 1)
        with self.assertRaises(TypeError):
            allocate(1.0, 1, 1)
        with self.assertRaises(TypeError):
            allocate(True, 1, 1)


if __name__ == "__main__":
    unittest.main()
