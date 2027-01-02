import unittest
from decimal import Decimal

from reference import adjusted, ranking


class BlockTest(unittest.TestCase):
    def test_exact_one_sided_and_capped(self):
        self.assertEqual(adjusted([1] * 21), 60 / 128)
        self.assertEqual(adjusted([1, 0, 0] * 6 + [-0.5, 0, 0]), 120 / 128)
        self.assertEqual(adjusted([-1] * 21), 1)
        self.assertEqual(adjusted([0] * 21), 1)

    def test_chronological_blocks(self):
        self.assertEqual(adjusted([1, 1, -2] * 7), 1)
        self.assertEqual(adjusted([1, 1, -1] * 7), 60 / 128)

    def test_absolute_tolerance_includes_ties(self):
        weekly = [1, 0, 0] * 6 + [Decimal("0.00000000005"), 0, 0]
        self.assertEqual(adjusted(weekly), 120 / 128)
        weekly[-3] = Decimal("0.0000000000500001")
        self.assertEqual(adjusted(weekly), 60 / 128)

    def test_large_values_do_not_lose_ties_or_overflow(self):
        weekly = [Decimal("1e308"), 0, 0] * 6 + [Decimal("5e-11"), 0, 0]
        self.assertEqual(adjusted(weekly), 120 / 128)
        self.assertEqual(adjusted([1e308] * 21), 60 / 128)

    def test_bad_weekly_data(self):
        for weekly in (None, "1" * 21, [1] * 20, [1] * 22):
            with self.subTest(weekly=weekly), self.assertRaises(ValueError):
                adjusted(weekly)
        for value in (float("nan"), float("inf"), -float("inf"), True, "1", None, 1j):
            with self.subTest(value=value), self.assertRaises(ValueError):
                adjusted([1] * 20 + [value])


class RankingTest(unittest.TestCase):
    def test_ranking_tiebreaks_and_zero(self):
        rows = {
            "d": [2, 0, 3], "c": [1, 1, -1], "b": [1, 2, 1],
            "a": [2, 1, 1], "e": [0, -1, 0], "f": [1, 1, -2],
        }
        self.assertEqual(ranking(rows), ["a", "b", "d", "c", "f", "e"])
        self.assertEqual(ranking({2: [1, 1], 1: [1, 1]}), [1, 2])
        self.assertEqual(ranking({}), [])

    def test_invalid_rows(self):
        for rows in (
            None, [], {"x": [1]}, {"x": [1] * 4}, {"x": [1, 2], "y": [1, 2, 3]},
            {"x": [1, float("nan")]}, {"x": [1, float("inf")]},
            {"x": [1, True]}, {"x": [1, "2"]}, {"x": None},
            {"a": [1, 2], 1: [1, 2]},
        ):
            with self.subTest(rows=rows), self.assertRaises(ValueError):
                ranking(rows)


if __name__ == "__main__":
    unittest.main()
