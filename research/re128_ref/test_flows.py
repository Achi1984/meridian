import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from flows import index  # noqa: E402


class IndexTest(unittest.TestCase):
    def test_ohne_einzahlung(self):
        r = index([1100.0, 1210.0], [0, 0])
        self.assertAlmostEqual(r[0], 1100.0)
        self.assertAlmostEqual(r[1], 1210.0)

    def test_einzahlung_ist_keine_rendite(self):
        r = index([1000.0, 1500.0], [0, 500])
        self.assertAlmostEqual(r[0], 1000.0)
        self.assertAlmostEqual(r[1], 1000.0)

    def test_einzahlung_am_ersten_tag(self):
        r = index([2100.0], [1000])
        self.assertAlmostEqual(r[0], 1050.0)

    def test_leer(self):
        self.assertEqual(index([], []), [])

    def test_fehler(self):
        with self.assertRaises(ValueError):
            index([1.0], [])
        with self.assertRaises(ValueError):
            index([0.0], [0])
        with self.assertRaises(ValueError):
            index([1.0], [-1])


if __name__ == "__main__":
    unittest.main()
