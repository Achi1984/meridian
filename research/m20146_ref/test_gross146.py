import unittest
from decimal import Decimal
from fractions import Fraction

from gross146 import decompose


class DecomposeTests(unittest.TestCase):
    def test_costs_and_funding_credits(self):
        rows = [(100, 5, 3), (-50, 2, -4), (0, 0, 0)]
        result = decompose(rows)
        self.assertEqual(result, (56, 7, -1, 50, Fraction(50, 3)))
        self.assertEqual(result[0] - result[1] - result[2], result[3])
        self.assertEqual(rows, [(100, 5, 3), (-50, 2, -4), (0, 0, 0)])

    def test_single_and_duplicate_entries(self):
        self.assertEqual(decompose([(10, 1, -2)]), (9, 1, -2, 10, 10))
        self.assertEqual(decompose(iter([(10, 1, -2)] * 2)), (18, 2, -4, 20, 10))

    def test_mixed_numeric_types_and_large_values(self):
        self.assertEqual(
            decompose([(Decimal("0.1"), Fraction(1, 5), -0.5)]),
            (Fraction(-1, 5), Fraction(1, 5), Fraction(-1, 2),
             Fraction(1, 10), Fraction(1, 10)),
        )
        self.assertEqual(decompose([(0.1, 0, 0)])[3], Fraction(0.1))
        self.assertEqual(decompose([(10**400, 0, 0)]), (10**400, 0, 0, 10**400, 10**400))

    def test_invalid_inputs(self):
        invalid = [
            None, [], [()], [(1, 2)], [(1, 2, 3, 4)], [None],
            [(1, -1, 0)], [(1, 0, None)], [("1", 0, 0)], [(True, 0, 0)],
        ]
        for value in (float("nan"), float("inf"), float("-inf"),
                      Decimal("NaN"), Decimal("Infinity")):
            for index in range(3):
                row = [1, 1, 1]
                row[index] = value
                invalid.append([row])
        for rows in invalid:
            with self.subTest(rows=rows), self.assertRaises(ValueError):
                decompose(rows)


if __name__ == "__main__":
    unittest.main()
