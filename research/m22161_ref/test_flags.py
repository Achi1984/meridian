import unittest

from research.m22161_ref.flags import flags


def base():
    return [100.0] * 97, [100.0] * 97


class FlagsTest(unittest.TestCase):
    def test_false_breakout(self):
        h, c = base()
        h[-1] = 105.0
        self.assertEqual(flags(h, c), (True, False))

    def test_no_breakout_when_close_above_max(self):
        h, c = base()
        h[-1] = c[-1] = 105.0
        self.assertFalse(flags(h, c)[0])

    def test_exhaustion(self):
        h, c = base()
        c[0] = 90.0
        c[-5] = 110.0
        h[-5] = 110.0
        self.assertEqual(flags(h, c), (False, True))

    def test_window_excludes_last_and_older(self):
        h, c = base()
        h[-22] = 200.0  # außerhalb des Fensters
        h[-1] = 101.0
        self.assertTrue(flags(h, c)[0])
        h[-21] = 200.0  # im Fenster
        self.assertFalse(flags(h, c)[0])

    def test_invalid(self):
        h, c = base()
        for bad in (
            (h[:96], c[:96]), (h + [100.0], c + [100.0]),
            ([0.0] + h[1:], c), (h[:-1] + [float("nan")], c),
            (h[:-1] + [float("inf")], c), (h, [-1.0] + c[1:]),
            ([99.0] + h[1:], c), (h, c[:-1] + [True]), (h, "x" * 97),
        ):
            with self.assertRaises(ValueError):
                flags(*bad)


if __name__ == "__main__":
    unittest.main()
