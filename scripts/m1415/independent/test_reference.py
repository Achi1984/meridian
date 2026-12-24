import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from reference import extend  # noqa: E402


class ExtendTest(unittest.TestCase):
    def test_true(self):
        self.assertTrue(extend(100, 105, 103))

    def test_gleich_entry_ist_false(self):
        self.assertFalse(extend(100, 100, 99))

    def test_gleich_3h_ist_false(self):
        self.assertFalse(extend(100, 105, 105))

    def test_unter_entry(self):
        self.assertFalse(extend(100, 99, 98))

    def test_unter_3h(self):
        self.assertFalse(extend(100, 105, 106))

    def test_ungueltig(self):
        nan, inf = float("nan"), float("inf")
        for args in [(0, 5, 4), (100, 0, -1), (-1, 5, 4), (100, nan, 1),
                     (100, inf, 1), (100, 105, nan), (nan, 5, 4),
                     (100, 105, inf), ("100", 105, 103), (None, 105, 103),
                     (True, 105, 103), (100, 105, 0)]:
            with self.subTest(args=args):
                self.assertFalse(extend(*args))


if __name__ == "__main__":
    unittest.main()
