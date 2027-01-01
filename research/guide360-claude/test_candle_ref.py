import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from candle_ref import flags


class CandleRefTest(unittest.TestCase):
    def test_long(self):
        self.assertEqual(flags(1, 10, 20, 0, 12), (True, True))
        self.assertEqual(flags(1, 2, 20, 0, 19), (False, False))

    def test_short(self):
        self.assertEqual(flags(-1, 10, 20, 0, 8), (True, True))
        self.assertEqual(flags(-1, 18, 20, 0, 1), (False, False))

    def test_grenzen_false(self):
        self.assertEqual(flags(1, 10, 20, 0, 15), (False, True))   # genau Viertelgrenze
        self.assertEqual(flags(-1, 10, 20, 0, 5), (False, True))
        self.assertEqual(flags(1, 5, 20, 0, 15), (False, False))   # Körper = halbe Spanne
        self.assertEqual(flags(1, 0, 20, 0, 10)[1], False)

    def test_dezimal_grenze(self):
        self.assertEqual(flags(1, 0.1, 0.4, 0.0, 0.3)[0], False)
        self.assertEqual(flags(1, 0.1, 0.3, 0.1, 0.25)[0], False)

    def test_ungueltig(self):
        for args in [(0, 1, 2, 0, 1), (1, 1, 1, 1, 1), (1, 1, 0, 2, 1), (1, 3, 2, 0, 1), (1, 1, 2, 0, 3)]:
            with self.assertRaises(ValueError):
                flags(*args)


if __name__ == "__main__":
    unittest.main()
