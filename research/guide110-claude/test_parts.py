import unittest
from parts import parts


class CheckParts(unittest.TestCase):
    def test_long(self):
        # r = 10 + 0.16 = 10.16
        p, f, c = parts(1, 100, 110, 90, 0.5, 10)
        self.assertAlmostEqual(p, 10 / 10.16)
        self.assertAlmostEqual(f, 0.5 / 10.16)
        self.assertAlmostEqual(c, -0.001 * 210 / 10.16)

    def test_short(self):
        p, f, c = parts(-1, 100, 90, 110, -0.5, 10)
        self.assertAlmostEqual(p, 10 / 10.16)
        self.assertAlmostEqual(f, -0.5 / 10.16)
        self.assertAlmostEqual(c, -0.001 * 190 / 10.16)

    def test_stress(self):
        # Stop-Verlust: Preis ≈ -R ohne Puffer, Kosten und Funding verschärfen
        p, f, c = parts(1, 100, 90, 90, -1, 50)
        self.assertAlmostEqual(p, -10 / 10.16)
        self.assertLess(p + f + c, -1.17)
        p, f, c = parts(-1, 100, 120, 110, -1, 50)
        self.assertLess(p, -1)

    def test_invalid(self):
        for a in [(0, 100, 110, 90, 0, 0), (1, 100, 110, 100, 0, 0),
                  (1, 100, 110, 110, 0, 0), (-1, 100, 90, 90, 0, 0),
                  (1, -1, 110, 90, 0, 0), (1, 100, 110, 90, float('nan'), 0),
                  (1, 100, 110, 90, 0, -1), (True, 100, 110, 90, 0, 0)]:
            with self.assertRaises(ValueError):
                parts(*a)


if __name__ == '__main__':
    unittest.main()
