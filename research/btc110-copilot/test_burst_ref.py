import itertools
import unittest

from burst_ref import peak


class PeakTests(unittest.TestCase):
    def test_empty_and_duplicate_seconds(self):
        self.assertEqual(peak([]), 0)
        self.assertEqual(peak([42, 42, 42]), 1)
        self.assertEqual(peak([1, 1, 2, 2, 3, 3]), 3)

    def test_half_open_boundary(self):
        self.assertEqual(peak([0, 59]), 2)
        self.assertEqual(peak([0, 60]), 1)
        self.assertEqual(peak([0, 59, 60]), 2)
        self.assertEqual(peak(list(range(61))), 60)

    def test_unsorted_input_and_later_peak(self):
        seconds = [300, 60, 2, 1, 61, 62, 63, 1]
        original = seconds[:]
        self.assertEqual(peak(seconds), 4)
        self.assertEqual(seconds, original)

    def test_negative_and_large_timestamps(self):
        self.assertEqual(peak([-61, -60, -1, 0]), 2)
        self.assertEqual(peak([10**20, 10**20 + 59, 10**20 + 60]), 2)

    def test_against_brute_force(self):
        values = (-60, -1, 0, 1, 59, 60)
        for size in range(5):
            for seconds in itertools.product(values, repeat=size):
                unique = set(seconds)
                expected = max(
                    (sum(start <= second < start + 60 for second in unique)
                     for start in unique),
                    default=0,
                )
                self.assertEqual(peak(list(seconds)), expected, seconds)


if __name__ == "__main__":
    unittest.main()
