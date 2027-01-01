import itertools
import unittest

from state_ref import classify


class TestClassify(unittest.TestCase):
    def test_paths_for_both_sides(self):
        cases = [
            ([11], "held"),
            ([10], "inside"),
            ([9], "inside"),
            ([11, 12, 11], "held"),
            ([9, 11], "reclaimed"),
            ([10, 11], "reclaimed"),
            ([11, 9, 11, 12], "reclaimed"),
            ([9, 11, 9], "inside"),
            ([9, 11, 10], "inside"),
            ([9, 11, 9, 11], "reclaimed"),
        ]
        for side in (1, -1):
            for prices, expected in cases:
                path = [10 + side * (price - 10) for price in prices]
                with self.subTest(side=side, prices=path):
                    self.assertEqual(classify(side, 10, path), expected)

    def test_all_short_paths_against_definition(self):
        for side in (1, -1):
            for length in range(1, 5):
                for prices in itertools.product((9, 10, 11), repeat=length):
                    inside = [side * (price - 10) <= 0 for price in prices]
                    expected = ("inside" if inside[-1] else
                                "reclaimed" if any(inside[:-1]) else "held")
                    with self.subTest(side=side, prices=prices):
                        self.assertEqual(classify(side, 10, iter(prices)), expected)


if __name__ == "__main__":
    unittest.main()
