import unittest

from atr_ref import atr


class AtrTests(unittest.TestCase):
    def test_simple_mean_including_both_gap_directions(self):
        rows = [(12.0, 10.0, 11.0)] * 12
        rows += [(15.0, 13.0, 9.0), (9.0, 7.0, 15.0)]
        result = atr(rows)
        self.assertIsInstance(result, float)
        self.assertAlmostEqual(result, 38.0 / 14)

    def test_flat_prices_and_large_values(self):
        self.assertEqual(atr([(5.0, 5.0, 5.0)] * 14), 0.0)
        self.assertEqual(atr([(1.1e308, 1e307, 1e307)] * 14), 1e308)

    def test_requires_exactly_14_rows(self):
        for count in (0, 13, 15, 20):
            with self.subTest(count=count), self.assertRaises(ValueError):
                atr([(12.0, 10.0, 11.0)] * count)

    def test_rejects_nonpositive_or_nonfinite_prices(self):
        for value in (0.0, -1.0, float("inf"), float("-inf"), float("nan")):
            for index in range(3):
                row = [12.0, 10.0, 11.0]
                row[index] = value
                with self.subTest(value=value, index=index), self.assertRaises(ValueError):
                    atr([tuple(row)] + [(12.0, 10.0, 11.0)] * 13)


if __name__ == "__main__":
    unittest.main()
