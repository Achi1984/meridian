import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from reference import block  # noqa: E402


class BlockTest(unittest.TestCase):
    def test_wahrheitstabelle(self):
        self.assertTrue(block(True, 99.0, 100.0))
        self.assertFalse(block(True, 100.0, 100.0))
        self.assertFalse(block(True, 101.0, 100.0))
        self.assertFalse(block(False, 99.0, 100.0))
        self.assertFalse(block(False, 101.0, 100.0))

    def test_ganzzahlen(self):
        self.assertTrue(block(True, 1, 2))

    def test_ungueltige_preise(self):
        for schlecht in (0, -1, float("nan"), float("inf"), None, "1", True):
            with self.assertRaises(ValueError):
                block(True, schlecht, 100.0)
            with self.assertRaises(ValueError):
                block(True, 100.0, schlecht)

    def test_ungueltiger_conflict(self):
        with self.assertRaises(ValueError):
            block(1, 99.0, 100.0)


if __name__ == "__main__":
    unittest.main()
