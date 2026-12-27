import unittest

from trend import flags


class TrendTests(unittest.TestCase):
    def test_output_length_and_warmup(self):
        prices = [100] * 199
        result = flags(prices)
        self.assertEqual(len(result), len(prices))
        self.assertEqual(result, [0] * len(prices))

    def test_equal_close_is_not_above_sma(self):
        self.assertEqual(flags([100] * 200), [0] * 200)
        self.assertEqual(flags([0.1] * 200), [0] * 200)

    def test_prior_close_above_or_below_inclusive_sma(self):
        self.assertEqual(flags([100] * 199 + [101,99])[-1], 1)
        self.assertEqual(flags([100] * 199 + [99,101])[-1], 0)

    def test_window_advances(self):
        prices = [100] * 200 + [101] + [100] * 200
        result = flags(prices)
        self.assertEqual(result[200:202], [0,1])
        self.assertEqual(result[-1], 0)


if __name__ == "__main__":
    unittest.main()

