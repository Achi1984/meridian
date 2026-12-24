import math
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import reference as r


class HolmTest(unittest.TestCase):
    def test_bekanntes_beispiel(self):
        got = r.holm([0.01, 0.04, 0.03, 0.005])
        for a, b in zip(got, [0.03, 0.06, 0.06, 0.02]):
            self.assertAlmostEqual(a, b)

    def test_monoton_und_gekappt(self):
        self.assertEqual(r.holm([0.5, 0.9]), [1.0, 1.0])

    def test_leer_und_einzeln(self):
        self.assertEqual(r.holm([]), [])
        self.assertEqual(r.holm([0.2]), [0.2])

    def test_ungueltig(self):
        with self.assertRaises(ValueError):
            r.holm([1.5])


class PlanungTest(unittest.TestCase):
    def test_threshold(self):
        self.assertEqual(r.threshold(1), 3)
        self.assertEqual(r.threshold(2), 3)
        self.assertGreater(r.threshold(1_000_000), 3)
        self.assertGreaterEqual(r.threshold(100), r.threshold(50))

    def test_weeks_n1(self):
        z = 3 + r.phi_inv(0.8)
        self.assertEqual(r.weeks(1, 0.5), math.ceil((z / 0.5) ** 2))
        self.assertEqual(r.weeks(1, 0.5), 60)

    def test_weeks_monoton(self):
        self.assertGreaterEqual(r.weeks(10, 0.3), r.weeks(10, 0.6))
        self.assertGreaterEqual(r.weeks(100, 0.3), r.weeks(1, 0.3))

    def test_effect_ungueltig(self):
        with self.assertRaises(ValueError):
            r.weeks(5, 0)


if __name__ == "__main__":
    unittest.main()
