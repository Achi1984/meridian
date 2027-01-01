import unittest

from corr import average


class AverageCorrelationTests(unittest.TestCase):
    def test_mixed_correlations_are_averaged(self):
        data = [[1, 2, 3], [1, 3, 2], [3, 2, 1]]
        self.assertAlmostEqual(average(data), -1 / 3)
        self.assertAlmostEqual(average(data[::-1]), -1 / 3)

    def test_orthogonal_and_identical_series(self):
        data = [[1, 0, -1], [1, -2, 1], [2, 0, -2]]
        self.assertAlmostEqual(average(data), 1 / 3)
        self.assertAlmostEqual(average([[1, 2], [3, 4], [5, 6]]), 1)

    def test_constant_series_in_each_position(self):
        for index in range(3):
            with self.subTest(index=index):
                data = [[1, 2, 3], [3, 2, 1], [1, 3, 2]]
                data[index] = [0.1, 0.1, 0.1]
                with self.assertRaises(ValueError):
                    average(data)

    def test_invalid_series_counts_and_lengths(self):
        for data in (
            [],
            [[1, 2], [2, 3]],
            [[1, 2]] * 4,
            [[], [], []],
            [[1], [2], [3]],
            [[1, 2], [1, 2, 3], [2, 3]],
        ):
            with self.subTest(data=data), self.assertRaises(ValueError):
                average(data)

    def test_non_finite_returns_rejected(self):
        for value in (float("nan"), float("inf"), float("-inf")):
            with self.subTest(value=value), self.assertRaises(ValueError):
                average([[1, 2], [3, value], [5, 6]])


if __name__ == "__main__":
    unittest.main()
