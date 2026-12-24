import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from reference import split  # noqa: E402


class SplitTest(unittest.TestCase):
    def test_normal(self):
        self.assertEqual(split(10, "1", "10"), 5)
        self.assertEqual(split(11, 1, 10), 5)

    def test_grenze_genau_5(self):
        self.assertEqual(split(2, "1", "5"), 1)

    def test_teilwert_unter_5(self):
        self.assertEqual(split(2, "1", "4.99"), 0)

    def test_restwert_unter_5(self):
        # Rest ist nie kleiner als Teil; Grenze über Dezimalwerte prüfen
        self.assertEqual(split(3, "1", "4.99"), 0)

    def test_ein_lot(self):
        self.assertEqual(split(1, "1", "1000"), 0)

    def test_float_preis_exakt(self):
        self.assertEqual(split(2, 0.1, 50), 1)  # 0.1*50 = 5 exakt über str
        self.assertEqual(split(2, 0.1, 49.9), 0)

    def test_ungueltig(self):
        for args in [(0, 1, 1), (-2, 1, 1), (2.0, 1, 1), (True, 1, 1),
                     (2, 0, 1), (2, -1, 1), (2, float("inf"), 1),
                     (2, float("nan"), 1), (2, 1, 0), (2, 1, float("inf"))]:
            with self.assertRaises(ValueError, msg=str(args)):
                split(*args)


if __name__ == "__main__":
    unittest.main()
