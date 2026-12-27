import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from year import omit  # noqa: E402


class OmitTest(unittest.TestCase):
    def test_synthetic(self):
        a = [0.10, 0.20, -0.05]
        b = [0.05, 0.10, 0.00]
        exp = [
            (1.2 * 0.95 - 1) - (1.1 * 1.0 - 1),
            (1.1 * 0.95 - 1) - (1.05 * 1.0 - 1),
            (1.1 * 1.2 - 1) - (1.05 * 1.1 - 1),
        ]
        got = omit(a, b)
        self.assertEqual(len(got), 3)
        for g, e in zip(got, exp):
            self.assertAlmostEqual(g, e)

    def test_equal_inputs_give_zero(self):
        self.assertEqual(omit([0.1, 0.2], [0.1, 0.2]), [0.0, 0.0])

    def test_single_year(self):
        self.assertEqual(omit([0.3], [0.1]), [0.0])

    def test_empty(self):
        self.assertEqual(omit([], []), [])

    def test_length_mismatch(self):
        with self.assertRaises(ValueError):
            omit([0.1], [0.1, 0.2])


if __name__ == "__main__":
    unittest.main()
