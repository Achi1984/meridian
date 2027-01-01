import unittest

from passive_ref import fills


class PassiveFillTests(unittest.TestCase):
    def test_long(self):
        cases = [
            (99, 100, 102, 98, True),
            (99, 100, 102, 99, False),
            (99, 100, 102, 99.5, False),
            (100, 100, 102, 98, False),
            (101, 100, 102, 98, False),
        ]
        for price, opening, high, low, expected in cases:
            with self.subTest(price=price, low=low):
                self.assertIs(fills(1, price, opening, high, low), expected)

    def test_short(self):
        cases = [
            (101, 100, 102, 98, True),
            (101, 100, 101, 98, False),
            (101, 100, 100.5, 98, False),
            (100, 100, 102, 98, False),
            (99, 100, 102, 98, False),
        ]
        for price, opening, high, low, expected in cases:
            with self.subTest(price=price, high=high):
                self.assertIs(fills(-1, price, opening, high, low), expected)

    def test_other_directions_do_not_fill(self):
        for direction in (0, 2, -2):
            with self.subTest(direction=direction):
                self.assertIs(fills(direction, 99, 100, 102, 98), False)
                self.assertIs(fills(direction, 101, 100, 102, 98), False)


if __name__ == "__main__":
    unittest.main()
