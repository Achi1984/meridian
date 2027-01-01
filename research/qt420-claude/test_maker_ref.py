import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from maker_ref import fill  # noqa: E402


class MakerRef(unittest.TestCase):
    def test_long_limit_abgerundet(self):
        # 100000 * 0.9998 = 99980.0 exakt
        self.assertEqual(fill(1, "100000", "99979.9", "100100"), 99980.0)
        # 67123.45 * 0.9998 = 67110.02 -> 67110.0
        self.assertEqual(fill(1, "67123.45", "67100", "67200"), 67110.0)

    def test_long_low_strikt(self):
        self.assertIsNone(fill(1, "100000", "99980.0", "100100"))
        self.assertIsNone(fill(1, "100000", "99990", "100100"))

    def test_short_limit_aufgerundet(self):
        self.assertEqual(fill(-1, "100000", "99900", "100020.1"), 100020.0)
        # 67123.45 * 1.0002 = 67136.87 -> 67136.9
        self.assertEqual(fill(-1, "67123.45", "67000", "67140"), 67136.9)

    def test_short_high_strikt(self):
        self.assertIsNone(fill(-1, "100000", "99900", "100020.0"))
        self.assertIsNone(fill(-1, "100000", "99900", "100010"))

    def test_float_eingaben_ueber_string(self):
        self.assertEqual(fill(1, 100000.0, 99979.9, 100100.0), 99980.0)

    def test_ungueltige_seite(self):
        with self.assertRaises(ValueError):
            fill(0, "1", "1", "1")


if __name__ == "__main__":
    unittest.main()
