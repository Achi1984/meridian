import os
import sys
import unittest
from fractions import Fraction as F

sys.path.insert(0, os.path.dirname(__file__))
from reference import classify, holm  # noqa: E402


class ClassifyTest(unittest.TestCase):
    def test_panic(self):
        # B=(0.2,0.5,0.6), h=4: v=-0.3/4<0 ; Grenze 20 % zählt
        r = classify(20, 50, 60, 100, 4)
        self.assertEqual(r[0], "panic")
        self.assertEqual(r[1], F(-3, 40))
        self.assertTrue(r[5] and not r[3] and not r[4])

    def test_onset_short(self):
        # B=(0.4,0.5,0.5): B1>=50 %, B0<50 %; a=(0.4-1+0.5)/1=-0.1
        r = classify(40, 50, 50, 100, 1)
        self.assertEqual(r[0], "onset")
        self.assertEqual(r[2], F(-1, 10))
        self.assertTrue(r[4] and not r[3] and not r[5])

    def test_onset_a_zero_no_short(self):
        # B=(0.4,0.5,0.6): a=0.4-1+0.6=0
        r = classify(40, 50, 60, 100, 1)
        self.assertEqual((r[0], r[2], r[4]), ("onset", 0, False))

    def test_decline(self):
        # B=(0.3,0.4,0.4): v<0, B1<50 %, B0>20 %; a=-0.1 -> short
        r = classify(30, 40, 40, 100, 12)
        self.assertEqual(r[0], "decline")
        self.assertEqual(r[2], F(-1, 10) / 144)
        self.assertTrue(r[4])

    def test_stabilize_v_zero(self):
        # v=0 genau -> stabilize; Pause
        r = classify(30, 30, 30, 100, 24)
        self.assertEqual((r[0], r[1]), ("stabilize", 0))
        self.assertTrue(r[5] and not r[3] and not r[4])

    def test_panic_needs_negative_v(self):
        # B0=0.2, v=0 -> nicht panic, sondern stabilize
        self.assertEqual(classify(20, 20, 20, 100, 1)[0], "stabilize")

    def test_recovery_long(self):
        # B=(0.5,0.4,0.3): B0 genau 50 % -> recovery; a=0.5-0.8+0.3=0
        r = classify(50, 40, 30, 100, 1)
        self.assertEqual((r[0], r[2], r[3]), ("recovery", 0, False))
        # B=(0.6,0.4,0.4): a=0.6-0.8+0.4=0.2>0 -> long
        r = classify(60, 40, 40, 100, 1)
        self.assertEqual((r[0], r[2], r[3]), ("recovery", F(1, 5), True))
        self.assertFalse(r[4] or r[5])

    def test_other(self):
        # B1>=50 %, B0>=50 %
        r = classify(60, 60, 60, 100, 4)
        self.assertEqual(r[0], "other")
        self.assertFalse(r[3] or r[4] or r[5])

    def test_exact_no_float_error(self):
        # B=(0.3,0.2,0.1)*: 3/10-2*2/10+1/10 ist in float ungleich 0
        r = classify(3, 2, 1, 10, 1)
        self.assertEqual(r[2], 0)

    def test_tuple_len_and_validation(self):
        self.assertEqual(len(classify(1, 1, 1, 2, 1)), 6)
        with self.assertRaises(ValueError):
            classify(5, 1, 1, 4, 1)
        with self.assertRaises(ValueError):
            classify(1, 1, 1, 0, 1)
        with self.assertRaises(ValueError):
            classify(1, 1, 1, 2, 0)
        with self.assertRaises(TypeError):
            classify(1.0, 1, 1, 2, 1)


class HolmTest(unittest.TestCase):
    def test_hand_example(self):
        p = [0.01, 0.04, 0.03, 0.005] + [1.0] * 276
        a = holm(p)
        # sortiert: .005*280, .01*279, .03*278, .04*277 -> 1.4, 2.79 ... gedeckelt
        self.assertEqual(len(a), 280)
        self.assertEqual(a[3], 1.0)
        self.assertTrue(all(x == 1.0 for x in a))

    def test_small_values(self):
        p = [1e-6, 2e-6, 1e-5] + [1.0] * 277
        a = holm(p)
        self.assertAlmostEqual(a[0], 280e-6)
        self.assertAlmostEqual(a[1], 279 * 2e-6)
        self.assertAlmostEqual(a[2], 278e-5)
        self.assertTrue(all(x == 1.0 for x in a[3:]))

    def test_monotone_and_order(self):
        # kleines p später in der Liste; Monotonie über Rang
        p = [1.0] * 278 + [1e-4, 1e-4]
        a = holm(p)
        self.assertAlmostEqual(a[278], 280e-4)
        self.assertAlmostEqual(a[279], 280e-4)  # max(280e-4, 279e-4)

    def test_unusable_is_one(self):
        p = [None, float("nan")] + [1e-9] * 278
        a = holm(p)
        self.assertEqual(a[0], 1.0)
        self.assertEqual(a[1], 1.0)
        self.assertAlmostEqual(a[2], 280e-9)

    def test_length(self):
        with self.assertRaises(ValueError):
            holm([0.5] * 279)
        self.assertEqual(holm([0.01, 0.04], expected=None), [0.02, 0.04])


if __name__ == "__main__":
    unittest.main()
