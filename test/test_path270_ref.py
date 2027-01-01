import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "research", "wt270-claude"))
from path270_ref import excursion  # noqa: E402


class ExcursionTest(unittest.TestCase):
    def test_long(self):
        mfe, mae = excursion(100, 1, [100, 110, 90, 105])
        self.assertAlmostEqual(mfe, 0.10)
        self.assertAlmostEqual(mae, 0.10)

    def test_short(self):
        mfe, mae = excursion(100, -1, [100, 120, 80])
        self.assertAlmostEqual(mfe, 0.20)
        self.assertAlmostEqual(mae, 0.20)

    def test_nur_eine_richtung_gibt_null(self):
        mfe, mae = excursion(100, 1, [100, 101, 105])
        self.assertAlmostEqual(mfe, 0.05)
        self.assertEqual(mae, 0.0)

    def test_einzelner_kontakt(self):
        self.assertEqual(excursion(50, -1, [50]), (0.0, 0.0))

    def test_ungueltig(self):
        for args in [(0, 1, [1]), (1, 0, [1]), (1, 1, []), (1, 1, [0])]:
            with self.assertRaises(ValueError):
                excursion(*args)


if __name__ == "__main__":
    unittest.main()
