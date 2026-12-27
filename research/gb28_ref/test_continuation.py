import unittest

from continuation import continuation


class ContinuationTests(unittest.TestCase):
    def test_inclusive_close_boundaries(self):
        for close in (100, 101, 102):
            with self.subTest(close=close):
                self.assertIs(continuation(100, 108, close, 10, 4), True)

    def test_close_outside_lower_quarter(self):
        for close in (99.999, 102.001, 109):
            with self.subTest(close=close):
                self.assertIs(continuation(100, 108, close, 10, 4), False)

    def test_invalid_range(self):
        for high in (100, 99):
            with self.subTest(high=high):
                self.assertIs(continuation(100, high, 100, 10, 4), False)

    def test_volume_must_be_positive(self):
        for volume in (0, -1):
            with self.subTest(volume=volume):
                self.assertIs(continuation(100, 108, 100, volume, -2), False)

    def test_seller_majority_is_strict(self):
        for buy, expected in ((4.999, True), (5, False), (6, False), (-1, True)):
            with self.subTest(buy=buy):
                self.assertIs(continuation(100, 108, 100, 10, buy), expected)


if __name__ == "__main__":
    unittest.main()
