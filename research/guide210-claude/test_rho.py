import unittest
from rho import rho


class Rho(unittest.TestCase):
    def setUp(self):
        self.a = [float(i % 7) + i * .01 for i in range(180)]

    def test_perfect(self):
        self.assertAlmostEqual(rho(self.a, self.a, 1, 1), 1)

    def test_sides(self):
        neg = [-x for x in self.a]
        self.assertAlmostEqual(rho(self.a, neg, 1, 1), -1)
        self.assertAlmostEqual(rho(self.a, neg, 1, -1), 1)
        self.assertAlmostEqual(rho(self.a, self.a, -1, -1), 1)
        self.assertAlmostEqual(rho(self.a, self.a, 1, -1), -1)

    def test_short(self):
        self.assertIsNone(rho(self.a[:179], self.a[:179], 1, 1))

    def test_constant(self):
        self.assertIsNone(rho(self.a, [1.0] * 180, 1, 1))
        self.assertIsNone(rho([2.0] * 180, self.a, 1, 1))

    def test_length_mismatch(self):
        self.assertIsNone(rho(self.a, self.a[:-1], 1, 1))


if __name__ == '__main__':
    unittest.main()
