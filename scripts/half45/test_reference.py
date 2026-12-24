import unittest

from reference import net


class NetTest(unittest.TestCase):
    def test_voll_ohne_funding_ohne_gebuehr(self):
        for x, y in zip(net(100, 0, 0.9, 0), (10.0, 0.0, 0.0)):
            self.assertAlmostEqual(x, y)

    def test_voll_mit_gebuehr_und_funding(self):
        n, c, f = net(100, 0.001, 0.9, 0.02)
        self.assertAlmostEqual(c, 100 * 0.001 + 90 * 0.001)
        self.assertAlmostEqual(f, 2.0)
        self.assertAlmostEqual(n, 10 + 2 - c)

    def test_verlust_bei_steigendem_preis(self):
        n, _, _ = net(100, 0, 1.1, 0)
        self.assertAlmostEqual(n, -10.0)

    def test_teilverkauf_funding_gewichtet(self):
        n, c, f = net(100, 0, 0.8, 0.04, partial=0.9, funding_at_partial=0.01)
        self.assertAlmostEqual(f, 1.0 + 50 * 0.03)
        self.assertAlmostEqual(n, 50 * 0.1 + 50 * 0.2 + f)
        self.assertEqual(c, 0)

    def test_teilverkauf_gebuehren(self):
        _, c, _ = net(100, 0.001, 0.8, 0, partial=0.9, funding_at_partial=0)
        self.assertAlmostEqual(c, 0.1 + 50 * 0.9 * 0.001 + 50 * 0.8 * 0.001)

    def test_partial_gleich_final_ohne_funding_entspricht_voll(self):
        a = net(100, 0.001, 0.9, 0)
        b = net(100, 0.001, 0.9, 0, partial=0.9, funding_at_partial=0)
        for x, y in zip(a, b):
            self.assertAlmostEqual(x, y)

    def test_partial_ohne_funding_at_partial_fehler(self):
        with self.assertRaises(ValueError):
            net(100, 0, 0.9, 0, partial=0.95)


if __name__ == "__main__":
    unittest.main()
