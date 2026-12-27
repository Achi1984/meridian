import unittest

from gold import weights


class GoldWeightsTests(unittest.TestCase):
    def test_allowed_quotes(self):
        cases = (
            (0.25, [1 / 12, 1 / 12, 1 / 3, 1 / 2]),
            (0.5, [1 / 6, 1 / 6, 1 / 3, 1 / 3]),
            (0.75, [1 / 4, 1 / 4, 1 / 3, 1 / 6]),
            (1, [1 / 3, 1 / 3, 1 / 3, 0]),
        )
        for q, expected in cases:
            with self.subTest(q=q):
                result = weights(q)
                self.assertIsInstance(result, list)
                self.assertEqual(len(result), 4)
                for actual, target in zip(result, expected):
                    self.assertAlmostEqual(actual, target)
                    self.assertGreaterEqual(actual, 0)
                self.assertAlmostEqual(sum(result), 1)

    def test_invalid_quotes_are_rejected(self):
        for q in (0, 0.3, 1.01, -0.25, float("nan"), float("inf"), None, "1", True):
            with self.subTest(q=q), self.assertRaises(ValueError):
                weights(q)


if __name__ == "__main__":
    unittest.main()
