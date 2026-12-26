import unittest
from reference import signal, hedged, holm


class SignalTest(unittest.TestCase):
    def test_positive(self):
        # Z = (0.03-0.01) - (0.01-0.01) = 0.02
        self.assertTrue(signal(0.03, 0.01, 0.01, 0.01))

    def test_zero_is_false(self):
        self.assertFalse(signal(0.02, 0.01, 0.02, 0.01))

    def test_negative(self):
        self.assertFalse(signal(0.0, 0.01, 0.02, 0.0))


class HedgedTest(unittest.TestCase):
    def test_beta_zero(self):
        self.assertAlmostEqual(hedged(0.02, 0.0, 0.1, 0.1, 0.1), 0.02)

    def test_long_anchor(self):
        # beta 0.5: Anker +0.5*(0.04-0.01) - 0.5*0.002 = 0.014; (0.02+0.014)/1.5
        self.assertAlmostEqual(hedged(0.02, 0.5, 0.04, 0.01, 0.002), 0.034 / 1.5)

    def test_short_anchor(self):
        # beta -0.5: -0.5*(0.04-0.01) - 0.5*0.002 = -0.016; (0.02-0.016)/1.5
        self.assertAlmostEqual(hedged(0.02, -0.5, 0.04, 0.01, 0.002), 0.004 / 1.5)

    def test_negative_funding_short(self):
        # Funding -0.01: Long erhält, Short-Anker zahlt 0.01: -0.01 - 0.001
        self.assertAlmostEqual(hedged(0.0, -1.0, 0.0, -0.01, 0.001), (-0.01 - 0.001) / 2.0)


class HolmTest(unittest.TestCase):
    def test_length(self):
        with self.assertRaises(ValueError):
            holm([0.5] * 319)

    def test_values(self):
        p = [1.0] * 320
        p[0], p[1], p[2] = 0.001, 0.0001, 0.5
        a = holm(p)
        self.assertAlmostEqual(a[1], 0.032)   # 320*0.0001
        self.assertAlmostEqual(a[0], 0.319)   # 319*0.001
        self.assertAlmostEqual(a[2], 1.0)     # 318*0.5 gekappt
        self.assertEqual(a[5], 1.0)

    def test_monotone(self):
        p = [0.00001] + [0.0001] * 319
        a = holm(p)
        self.assertAlmostEqual(a[0], 0.0032)
        self.assertAlmostEqual(a[1], 0.0319)  # 319*0.0001 > 0.0032

    def test_invalid(self):
        with self.assertRaises(ValueError):
            holm([1.5] * 320)


if __name__ == "__main__":
    unittest.main()
