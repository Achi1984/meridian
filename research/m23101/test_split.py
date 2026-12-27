import math
import unittest

from split import split


class SplitTest(unittest.TestCase):
    def test_positive(self):
        net = [float(i) for i in range(289)]
        r = split(net)
        self.assertEqual(len(r), 289)
        self.assertEqual(r[:98], net[:98])
        self.assertEqual(r[98], 0.5 * 97 + 0.5 * 98)
        self.assertEqual(r[288], 0.5 * 97 + 0.5 * 288)

    def test_nonpositive(self):
        net = [-float(i) for i in range(289)]
        r = split(net)
        self.assertEqual(r[:98], net[:98])
        self.assertTrue(all(x == net[97] for x in r[98:]))
        net[96] = 0.0
        self.assertEqual(split(net)[200], net[97])

    def test_errors(self):
        good = [1.0] * 289
        for bad in ([1.0] * 288, [1.0] * 290, None, 5,
                    good[:5] + [math.nan] + good[6:],
                    good[:5] + [math.inf] + good[6:],
                    good[:5] + ["x"] + good[6:],
                    good[:5] + [True] + good[6:]):
            with self.assertRaises(ValueError):
                split(bad)

    def test_input_unchanged(self):
        net = [1.0] * 289
        split(net)
        self.assertEqual(net, [1.0] * 289)


if __name__ == "__main__":
    unittest.main()
