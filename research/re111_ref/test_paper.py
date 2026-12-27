import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from paper import targets  # noqa: E402


class PaperTest(unittest.TestCase):
    def test_re102_nutzt_bread(self):
        r = targets("RE102", 0.25, 0.5, 0)
        self.assertEqual(len(r), 4)
        for x in r[:3]:
            self.assertAlmostEqual(x, 950 / 3 * 0.5)
        self.assertAlmostEqual(r[3], 25)

    def test_re103_nutzt_q_und_trend(self):
        r = targets("RE103", 0.75, 0.25, 1)
        for x in r[:3]:
            self.assertAlmostEqual(x, 950 / 3 * 0.75)
        self.assertAlmostEqual(r[3], 50)
        self.assertEqual(targets("RE103", 1, 1, 0)[3], 0)

    def test_voll(self):
        self.assertAlmostEqual(sum(targets("RE102", 1, 1, 0)), 1000)

    def test_ungueltig(self):
        for a in (("X", 1, 1, 0), ("RE102", 0.3, 1, 0), ("RE102", 1, 2, 0), ("RE103", 1, 1, 2)):
            with self.assertRaises(ValueError):
                targets(*a)


if __name__ == "__main__":
    unittest.main()
