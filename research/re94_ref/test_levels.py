import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(__file__))
from levels import paths  # noqa: E402


def series(n, f):
    return [f(i) for i in range(n)]


class LevelsTest(unittest.TestCase):
    def test_up(self):
        c = series(300, lambda i: 100 + i)
        self.assertEqual(paths(c, [250, 280], [0.9, None]), ([1.0, 1.0], [1.0, 1.0]))

    def test_down_all_three(self):
        c = series(300, lambda i: 400 - i)
        r93, r94 = paths(c, [250], [0.9])
        self.assertEqual(r93, [0.25])
        self.assertEqual(r94, [0.25])

    def test_strict_below(self):
        c = [100.0] * 300
        self.assertEqual(paths(c, [250], [None])[0], [1.0])

    def test_breadth_and_ramp(self):
        up = series(260, lambda i: 100 + i)
        down = up + series(40, lambda i: 360 - 10 * i)
        # Monat 1 steigend breite schwach: 0.75; dann 2 Monate Erholung
        r93, r94 = paths(up, [230, 250, 259], [0.4, 0.9, None])
        self.assertEqual(r93, [1.0, 1.0, 1.0])
        self.assertEqual(r94, [0.75, 1.0, 1.0])
        # sofortige Reduktion
        r93, r94 = paths(down, [259, 299], [0.9, 0.9])
        self.assertEqual(r94[0], 1.0)
        self.assertLess(r94[1], 1.0)

    def test_ramp_limit(self):
        c = series(300, lambda i: 100 + i)
        _, r94 = paths(c, [250, 260], [0.0, 0.9])
        self.assertEqual(r94, [0.75, 1.0])


if __name__ == "__main__":
    unittest.main()
