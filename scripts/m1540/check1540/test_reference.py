import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from reference import sign_p  # noqa: E402


class SignPTest(unittest.TestCase):
    def test_leer_und_nullen(self):
        self.assertIsNone(sign_p([]))
        self.assertIsNone(sign_p([0, 0.0, -0.0]))

    def test_nan_wird_ignoriert(self):
        self.assertIsNone(sign_p([float("nan")]))

    def test_einseitig_alle_gleich(self):
        self.assertAlmostEqual(sign_p([1] * 10), 2 / 1024)

    def test_ausgeglichen_max_eins(self):
        self.assertEqual(sign_p([1, -1]), 1.0)
        self.assertEqual(sign_p([1, -1, 2, -2]), 1.0)

    def test_nullen_ignoriert(self):
        self.assertEqual(sign_p([0, 1, 0, 1, 1]), sign_p([1, 1, 1]))
        self.assertAlmostEqual(sign_p([1, 1, 1]), 0.25)

    def test_bekannter_wert(self):
        # n=10, k=1: 2*(1+10)/1024
        self.assertAlmostEqual(sign_p([1] * 9 + [-1]), 22 / 1024)

    def test_symmetrie(self):
        self.assertEqual(sign_p([1, 1, 1, -1]), sign_p([-1, -1, -1, 1]))


if __name__ == "__main__":
    unittest.main()
