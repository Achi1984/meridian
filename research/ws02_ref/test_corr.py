import math
import unittest

from corr import pairs


class PairsTests(unittest.TestCase):
    def test_sorted_unique_pairs_and_known_correlations(self):
        curves = {
            "z": [4, 3, 2, 1],
            "a": [1, 2, 3, 4],
            "m": [1, -1, -1, 1],
        }
        result = pairs(curves)
        self.assertEqual(list(result), [("a", "m"), ("a", "z"), ("m", "z")])
        self.assertAlmostEqual(result["a", "m"], 0)
        self.assertAlmostEqual(result["a", "z"], -1)
        self.assertAlmostEqual(result["m", "z"], 0)
        self.assertEqual(curves["a"], [1, 2, 3, 4])
        self.assertAlmostEqual(pairs({"a": [1, 2, 3], "b": [2, 4, 6]})["a", "b"], 1)

    def test_only_latest_60_returns_are_used(self):
        x = list(range(60))
        y = list(reversed(x))
        result = pairs({"a": [10000] + x, "b": [10000] + y})
        self.assertAlmostEqual(result["a", "b"], -1)
        self.assertAlmostEqual(pairs({"a": x, "b": [0] * 10 + y})["a", "b"], -1)

    def test_constant_window_returns_none(self):
        result = pairs({"a": [0] + [1] * 60, "b": list(range(61)), "c": [2] * 61})
        self.assertEqual(result, {("a", "b"): None, ("a", "c"): None, ("b", "c"): None})

    def test_empty_and_single_curve_have_no_pairs(self):
        self.assertEqual(pairs({}), {})
        self.assertEqual(pairs({"a": []}), {})

    def test_invalid_paired_windows_are_rejected(self):
        for x, y in [([], []), ([1], [2]), ([1, 2], [1, 2, 3])]:
            with self.subTest(x=x, y=y), self.assertRaises(ValueError):
                pairs({"a": x, "b": y})
        for value in (math.nan, math.inf, -math.inf):
            with self.subTest(value=value), self.assertRaises(ValueError):
                pairs({"a": [1, value], "b": [1, 2]})


if __name__ == "__main__":
    unittest.main()
