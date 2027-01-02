import unittest

from divergence import divergence


class DivergenceTest(unittest.TestCase):
    def test_rising_close_and_falling_volume(self):
        closes = [100] * 14
        closes[0] = 102
        closes[-2] = 102
        closes[-1] = 101
        self.assertTrue(divergence(closes, [10] * 7 + [9] * 7))

    def test_close_is_compared_to_seven_days_before(self):
        closes = [100] * 14
        closes[-8] = 101
        closes[-7] = 99
        closes[-1] = 100
        self.assertFalse(divergence(closes, [10] * 7 + [9] * 7))

    def test_equal_or_lower_close_is_not_divergence(self):
        for last in (100, 99):
            with self.subTest(last=last):
                self.assertFalse(divergence([100] * 13 + [last], [10] * 7 + [9] * 7))

    def test_equal_or_higher_volume_is_not_divergence(self):
        closes = [100] * 13 + [101]
        for recent in (10, 11):
            with self.subTest(recent=recent):
                self.assertFalse(divergence(closes, [10] * 7 + [recent] * 7))

    def test_weekly_volume_sums_include_all_fourteen_values(self):
        closes = [100] * 13 + [101]
        self.assertTrue(divergence(closes, [2] + [1] * 13))
        self.assertFalse(divergence(closes, [1] * 13 + [2]))

    def test_requires_exactly_fourteen_values_in_each_sequence(self):
        for closes_length, volumes_length in ((0, 0), (13, 14), (14, 13), (15, 14), (14, 15)):
            with self.subTest(closes_length=closes_length, volumes_length=volumes_length):
                with self.assertRaises(ValueError):
                    divergence([100] * closes_length, [10] * volumes_length)


if __name__ == "__main__":
    unittest.main()
