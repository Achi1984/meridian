import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from reference import signal  # noqa: E402

V = [1, 1, 1, 2, 2, 2]


class SignalTest(unittest.TestCase):
    def test_true(self):
        self.assertIs(signal(100, 100, 106, 10, 9, V), True)

    def test_ratio_boundary(self):
        self.assertTrue(signal(100, 100, 105, 10, 9, V))
        self.assertFalse(signal(100, 100, 104.99, 10, 9, V))

    def test_p6_ratio_not_above_p3_ratio(self):
        self.assertFalse(signal(100, 105, 110.25, 10, 9, V))  # gleich
        self.assertFalse(signal(100, 110, 115.5, 10, 9, V))   # kleiner

    def test_oi(self):
        self.assertFalse(signal(100, 100, 106, 10, 10, V))
        self.assertFalse(signal(100, 100, 106, 10, 11, V))

    def test_volumes(self):
        self.assertFalse(signal(100, 100, 106, 10, 9, [1, 1, 1, 1, 1, 1]))
        self.assertFalse(signal(100, 100, 106, 10, 9, [2, 2, 2, 1, 1, 1]))

    def test_invalid(self):
        for args in [
            (0, 100, 106, 10, 9, V), (100, -1, 106, 10, 9, V),
            (100, 100, 0, 10, 9, V), (100, 100, 106, 0, 9, V),
            (100, 100, 106, 10, -1, V), (100, 100, 106, 10, 9, [1, 1, 1, 2, 2, 0]),
            (100, 100, 106, 10, 9, [1, 1, 1, 2, 2]),
            (100, 100, 106, 10, 9, V + [3]),
            (100, 100, 106, 10, 9, None),
            (None, 100, 106, 10, 9, V),
            (100, 100, 106, 10, None, V),
            ("100", 100, 106, 10, 9, V),
            (True, 100, 106, 10, 9, V),
            (float("nan"), 100, 106, 10, 9, V),
            (100, 100, float("inf"), 10, 9, V),
            (100, 100, 106, 10, 9, [1, 1, 1, 2, 2, None]),
            (100, 100, 106, 10, 9, 5),
        ]:
            self.assertIs(signal(*args), False, args)


if __name__ == "__main__":
    unittest.main()
