import unittest

from regime import weight


class WeightTest(unittest.TestCase):
    def test_abwaerts_ohne_dist(self):
        self.assertEqual(weight(-1, False), (0, 0.5))

    def test_sonst_voll(self):
        for state in (-1, 0, 1):
            for dist in (False, True):
                if (state, dist) != (-1, False):
                    self.assertEqual(weight(state, dist), (1, 1))

    def test_ungueltiger_state(self):
        for bad in (2, -2, True, 0.0, 1.0, "1", None):
            with self.assertRaises(ValueError):
                weight(bad, False)

    def test_ungueltiges_dist(self):
        for bad in (0, 1, None, "False"):
            with self.assertRaises(ValueError):
                weight(0, bad)


if __name__ == "__main__":
    unittest.main()
