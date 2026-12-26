import math
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from reference import classify, holm, measures  # noqa: E402


class ClassifyTest(unittest.TestCase):
    def test_wave_has_priority(self):
        self.assertEqual(classify(5, 0.2, 1.0), "wave")
        self.assertEqual(classify(5, 0.0, None), "wave")

    def test_wave_needs_n_above_3(self):
        self.assertEqual(classify(3, 0.0, 0.9), "cluster")

    def test_single(self):
        self.assertEqual(classify(1, None, None), "single")
        self.assertEqual(classify(1, 0.0, None), "single")

    def test_cluster_and_mixed(self):
        self.assertEqual(classify(4, 0.21, 0.5), "cluster")
        self.assertEqual(classify(4, 0.5, 0.49), "mixed")
        self.assertEqual(classify(2, None, 0.5), "cluster")

    def test_missing(self):
        self.assertEqual(classify(4, None, 0.9), "missing")
        self.assertEqual(classify(4, 0.5, None), "missing")
        self.assertEqual(classify(2, 0.5, None), "missing")


class MeasuresTest(unittest.TestCase):
    def test_slope_and_weights(self):
        # log2: 0,1,2 ; Mittel 1,3,5 -> Steigung 2. Tag=3, Einzel=(1*1+3*1+5*2)/4=3.5
        s, d = measures([1, 2, 4], [1.0, 3.0, 5.0], [1, 1, 2])
        self.assertAlmostEqual(s, 2.0)
        self.assertAlmostEqual(d, -0.5)

    def test_intercept_matters(self):
        s, _ = measures([2, 4], [10.0, 10.0], [1, 1])
        self.assertAlmostEqual(s, 0.0)

    def test_excludes_empty_days(self):
        s, d = measures([1, 2, 8], [1.0, 3.0, 99.0], [1, 1, 0])
        self.assertAlmostEqual(s, 2.0)
        self.assertAlmostEqual(d, 0.0)

    def test_degenerate(self):
        self.assertEqual(measures([], [], []), (None, None))
        s, d = measures([2, 2], [1.0, 3.0], [1, 3])
        self.assertIsNone(s)
        self.assertAlmostEqual(d, 2.0 - 2.5)
        with self.assertRaises(ValueError):
            measures([1], [1.0, 2.0], [1])


class HolmTest(unittest.TestCase):
    def test_small(self):
        # sortiert 0.01,0.03,0.04: 3*0.01=.03, 2*.03=.06, 1*.04=.04->max .06
        self.assertEqual([round(x, 10) for x in holm([0.04, 0.01, 0.03])], [0.06, 0.03, 0.06])

    def test_cap_at_one(self):
        self.assertEqual(holm([0.9, 1.0]), [1.0, 1.0])

    def test_352(self):
        r = holm([0.0001] + [1.0] * 351)
        self.assertEqual(len(r), 352)
        self.assertTrue(math.isclose(r[0], 0.0352))
        self.assertTrue(all(x == 1.0 for x in r[1:]))

    def test_explicit_m(self):
        self.assertTrue(math.isclose(holm([0.001], m=352)[0], 0.352))


if __name__ == "__main__":
    unittest.main()
