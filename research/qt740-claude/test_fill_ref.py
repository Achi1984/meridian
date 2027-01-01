import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fill_ref import take  # noqa: E402

ROWS = [(10.0, 2.0), (20.0, 3.0), (30.0, 5.0)]


class TakeTest(unittest.TestCase):
    def test_stueck_anteilig(self):
        self.assertEqual(take(ROWS, 3.0, False), (3.0, 40.0))

    def test_geld_anteilig(self):
        q, m = take(ROWS, 40.0, True)
        self.assertAlmostEqual(q, 3.0)
        self.assertAlmostEqual(m, 40.0)

    def test_genau_eine_zeile(self):
        self.assertEqual(take(ROWS, 2.0, False), (2.0, 20.0))
        self.assertEqual(take(ROWS, 20.0, True), (2.0, 20.0))

    def test_ziel_groesser_als_tape(self):
        self.assertEqual(take(ROWS, 100.0, False), (10.0, 230.0))
        self.assertEqual(take(ROWS, 1000.0, True), (10.0, 230.0))

    def test_leer_und_null(self):
        self.assertEqual(take([], 5.0, False), (0.0, 0.0))
        self.assertEqual(take(ROWS, 0, True), (0.0, 0.0))


if __name__ == "__main__":
    unittest.main()
