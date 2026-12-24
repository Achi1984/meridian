import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from reference import band  # noqa: E402


class BandTest(unittest.TestCase):
    def test_grenzen(self):
        self.assertEqual(band(100, 49.99), 0)
        self.assertEqual(band(100, 50), 1)
        self.assertEqual(band(100, 99.99), 1)
        self.assertEqual(band(100, 100), 2)
        self.assertEqual(band(100, 149.99), 2)
        self.assertEqual(band(100, 150), 3)
        self.assertEqual(band(100, 1000), 3)

    def test_ganzzahlen_und_klein(self):
        self.assertEqual(band(2, 1), 1)
        self.assertEqual(band(1e-9, 1e-9), 2)
        self.assertEqual(band(1, 3), 3)

    def test_ungueltig(self):
        for first, last in [(0, 1), (1, 0), (-1, 1), (1, -1), (float("nan"), 1),
                            (1, float("inf")), (float("inf"), 1), (None, 1),
                            ("1", 1), (True, 1), (1, False)]:
            with self.subTest(first=first, last=last):
                with self.assertRaises(ValueError):
                    band(first, last)

    def test_ueberlauf(self):
        with self.assertRaises(ValueError):
            band(1e-320, 1e308)


if __name__ == "__main__":
    unittest.main()
