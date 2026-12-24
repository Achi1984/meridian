import itertools
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from reference import select  # noqa: E402


class SelectTest(unittest.TestCase):
    def test_age_30_immer_ausgewaehlt(self):
        for keep, phase in itertools.product((True, False), ("up", "down", "flat")):
            self.assertEqual(select(30, keep, phase), (True, True))

    def test_age_7_nur_keep_und_flat(self):
        self.assertEqual(select(7, True, "flat"), (True, False))
        for keep, phase in itertools.product((True, False), ("up", "down", "flat")):
            if (keep, phase) != (True, "flat"):
                self.assertEqual(select(7, keep, phase), (False, False))

    def test_ungueltig(self):
        for args in [(1, True, "up"), (7.0, True, "up"), (True, True, "up"),
                     (None, True, "up"), ("7", True, "up"),
                     (7, 1, "flat"), (7, None, "flat"), (7, "True", "flat"),
                     (7, True, "sideways"), (7, True, "UP"), (7, True, None),
                     (30, True, 1)]:
            with self.assertRaises(ValueError, msg=args):
                select(*args)


if __name__ == "__main__":
    unittest.main()
