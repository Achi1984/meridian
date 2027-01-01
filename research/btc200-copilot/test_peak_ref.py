import itertools
import unittest

from peak_ref import peak


class PeakTest(unittest.TestCase):
    def test_examples(self):
        cases = [
            ([], 0),
            ([42], 1),
            ([5, 5, 5], 1),
            ([0, 59], 2),
            ([0, 60], 1),
            ([60, 59, 0, 59], 2),
            ([-61, -60, -1, 0], 2),
            ([0, 61, 62, 63], 3),
            (list(range(60)), 60),
        ]
        for seconds, expected in cases:
            with self.subTest(seconds=seconds):
                original = seconds[:]
                self.assertEqual(peak(seconds), expected)
                self.assertEqual(seconds, original)

    def test_against_direct_window_count(self):
        values = (-61, -60, -1, 0, 1, 59, 60, 61, 120)
        for length in range(5):
            for seconds in itertools.product(values, repeat=length):
                distinct = set(seconds)
                expected = max(
                    (sum(start <= second < start + 60 for second in distinct)
                     for start in distinct),
                    default=0,
                )
                self.assertEqual(peak(list(seconds)), expected, seconds)


if __name__ == "__main__":
    unittest.main()
