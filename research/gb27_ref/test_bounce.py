import math
import unittest

from bounce import bounce


class BounceTest(unittest.TestCase):
    def test_true(self):
        self.assertIs(bounce(10, 8, 9), True)

    def test_false(self):
        self.assertIs(bounce(10, 8, 8), False)
        self.assertIs(bounce(10, 8, 10), False)
        self.assertIs(bounce(10, 8, 7), False)
        self.assertIs(bounce(10, 8, 11), False)
        self.assertIs(bounce(8, 10, 9), False)

    def test_invalid(self):
        for bad in (0, -1, math.nan, math.inf, -math.inf, "1", None, True):
            for args in ((bad, 8, 9), (10, bad, 9), (10, 8, bad)):
                with self.assertRaises(ValueError):
                    bounce(*args)


if __name__ == "__main__":
    unittest.main()
