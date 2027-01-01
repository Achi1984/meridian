import random
import unittest
from decimal import Decimal
from fractions import Fraction

from research.m2069_ref.peak import peak


class PeakTests(unittest.TestCase):
    def test_empty_and_single_interval(self):
        self.assertEqual(peak([]), 0)
        self.assertEqual(peak([(0, 1796083199999, 25)]), 25)

    def test_overlap_nesting_and_unsorted_input(self):
        rows = [(4, 8, 30), (1, 10, 100), (2, 6, 50), (11, 12, 500)]
        self.assertEqual(peak(rows), 500)
        self.assertEqual(peak(rows[:3]), 180)
        self.assertEqual(rows[0], (4, 8, 30))

    def test_touching_intervals_do_not_overlap(self):
        self.assertEqual(peak([(0, 5, 100), (5, 10, 200)]), 200)
        self.assertEqual(peak([(0, 5, 100), (5, 10, 200), (2, 8, 50)]), 250)

    def test_no_loss_of_small_open_nominal(self):
        rows = [(0, 2, 10**30), (1, 4, 1), (2, 3, 10**30)]
        self.assertEqual(peak(rows), 10**30 + 1)
        rows = [(0, 2, 1e30), (1, 4, 1.0), (2, 3, 1e30)]
        self.assertEqual(peak(rows), Fraction(1e30) + 1)
        self.assertEqual(peak([(0, 2, Decimal("0.1")), (1, 3, Decimal("0.2"))]),
                         Fraction(3, 10))

    def test_invalid_intervals_and_nominals_are_rejected(self):
        for row in [(-1, 1, 1), (1, 1, 1), (2, 1, 1),
                    (0, 1796083200000, 1), (0, 1, 0), (0, 1, -1),
                    (0, 1, float("nan")), (0, 1, float("inf")),
                    (0, 1, True), (0, 1, "1")]:
            with self.subTest(row=row), self.assertRaises(ValueError):
                peak([row])

    def test_matches_independent_synthetic_oracle(self):
        rng = random.Random(2069)
        for _ in range(100):
            rows = []
            for _ in range(rng.randrange(20)):
                entry = rng.randrange(20)
                rows.append((entry, rng.randrange(entry + 1, 22), rng.randrange(1, 100)))
            expected = max(
                (sum(amount for entry, exit_, amount in rows if entry <= t < exit_)
                 for t in range(22)),
                default=0,
            )
            self.assertEqual(peak(rows), expected)


if __name__ == "__main__":
    unittest.main()
