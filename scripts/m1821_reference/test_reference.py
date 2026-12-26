import unittest

from reference import decompose, holm


class DecomposeTest(unittest.TestCase):
    def test_hand_calculated(self):
        # Alle: 0.10, 0.00, -0.04 -> Mittel 0.02. Gebucht: 0.10 (200), 0.00 (100).
        # Mittel gebucht 0.05, Volumen 300.
        # Qualität 300*0.02=6; Auswahl 300*0.03=9; Größe 20-15=5; Rest 22-20=2.
        q, s, g, r = decompose([0.10, 0.0, -0.04], [0.10, 0.0], [200.0, 100.0], [18.0, 4.0])
        self.assertAlmostEqual(q, 6.0)
        self.assertAlmostEqual(s, 9.0)
        self.assertAlmostEqual(g, 5.0)
        self.assertAlmostEqual(r, 2.0)
        self.assertAlmostEqual(q + s + g + r, 22.0)

    def test_equal_size_no_forced_exit(self):
        q, s, g, r = decompose([0.02, -0.02], [0.02], [100.0], [2.0])
        self.assertAlmostEqual(q, 0.0)
        self.assertAlmostEqual(s, 2.0)
        self.assertAlmostEqual(g, 0.0)
        self.assertAlmostEqual(r, 0.0)

    def test_empty(self):
        self.assertEqual(decompose([0.1], [], [], []), (0.0, 0.0, 0.0, 0.0))

    def test_length_mismatch(self):
        with self.assertRaises(ValueError):
            decompose([0.1], [0.1], [1.0, 2.0], [0.1])


class HolmTest(unittest.TestCase):
    def test_hand_calculated(self):
        p = [1.0] * 160
        p[0], p[1], p[2] = 0.0001, 0.0002, 0.01
        a = holm(p)
        self.assertAlmostEqual(a[0], 160 * 0.0001)
        self.assertAlmostEqual(a[1], 159 * 0.0002)
        self.assertAlmostEqual(a[2], 158 * 0.01 if 158 * 0.01 < 1 else 1.0)
        self.assertEqual(a[3], 1.0)

    def test_monotone_and_cap(self):
        # 0.001 -> 0.16, 0.0011 -> 159*0.0011=0.1749, danach nie kleiner
        p = [0.001, 0.0011] + [0.5] * 158
        a = holm(p)
        self.assertAlmostEqual(a[0], 0.16)
        self.assertAlmostEqual(a[1], 0.1749)
        self.assertTrue(all(x == 1.0 for x in a[2:]))

    def test_invalid_is_one(self):
        p = [float("nan")] * 160
        self.assertEqual(holm(p), [1.0] * 160)

    def test_length(self):
        with self.assertRaises(ValueError):
            holm([0.1] * 10)


if __name__ == "__main__":
    unittest.main()
