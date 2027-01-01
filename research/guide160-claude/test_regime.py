import itertools
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from regime import weight  # noqa: E402


class WeightTest(unittest.TestCase):
    def test_abgeschwaecht(self):
        self.assertEqual(weight(-1, False), (0, 0.5))

    def test_volles_gewicht(self):
        for state, dist in itertools.product((-1, 0, 1), (False, True)):
            if (state, dist) != (-1, False):
                self.assertEqual(weight(state, dist), (1, 1), (state, dist))

    def test_ungueltiger_state(self):
        for bad in (2, -2, 0.0, 1.0, True, False, None, "1"):
            with self.assertRaises(ValueError, msg=repr(bad)):
                weight(bad, True)

    def test_ungueltiges_dist(self):
        for bad in (0, 1, None, "False"):
            with self.assertRaises(ValueError, msg=repr(bad)):
                weight(0, bad)


if __name__ == "__main__":
    unittest.main()
