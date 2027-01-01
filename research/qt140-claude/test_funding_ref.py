import math
import unittest

from funding_ref import stress


class StressTest(unittest.TestCase):
    def test_basis(self):
        self.assertAlmostEqual(stress(100, 10, [1000, -2000], 10), 100 - 10 - 3.0)

    def test_vorzeichen_egal(self):
        self.assertEqual(stress(5, 0, [-500], 20), stress(5, 0, [500], 20))

    def test_negatives_gross(self):
        self.assertAlmostEqual(stress(-50, 1, [1000], 100), -61.0)

    def test_leer_und_null(self):
        self.assertEqual(stress(7, 2, [], 50), 5.0)
        self.assertEqual(stress(7, 2, [1000], 0), 5.0)

    def test_float_typ(self):
        self.assertIsInstance(stress(1, 0, [], 0), float)

    def test_fehlende_betraege(self):
        self.assertIsNone(stress(None, 1, [1], 1))
        self.assertIsNone(stress(1, None, [1], 1))
        self.assertIsNone(stress(1, 1, None, 1))
        self.assertIsNone(stress(1, 1, [1, None], 1))
        self.assertIsNone(stress(1, 1, [1], None))

    def test_ungueltig(self):
        for args in [(math.nan, 0, [1], 1), (1, -1, [1], 1), (1, 0, [1], -1),
                     (1, 0, [math.inf], 1), (1, 0, [1], math.inf), (True, 0, [1], 1)]:
            with self.assertRaises(ValueError):
                stress(*args)

    def test_eingabe_unveraendert(self):
        n = [1, -2]
        stress(0, 0, n, 1)
        self.assertEqual(n, [1, -2])


if __name__ == "__main__":
    unittest.main()
