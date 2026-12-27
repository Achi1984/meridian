import unittest
from research.m2361_ref.dynamic import exit_step


def base():
    return [1.0] * 289, [100.0 + i for i in range(289)], [1.0] * 289


class T(unittest.TestCase):
    def test_no_exit(self):
        n, p, v = base()
        self.assertEqual(exit_step(n, p, v), 288)

    def test_net(self):
        n, p, v = base()
        n[112] = 0
        self.assertEqual(exit_step(n, p, v), 113)

    def test_net_off_grid_ignored(self):
        n, p, v = base()
        n[100] = -1
        self.assertEqual(exit_step(n, p, v), 288)

    def test_price(self):
        n, p, v = base()
        p[128] = p[112]
        self.assertEqual(exit_step(n, p, v), 129)

    def test_volume(self):
        n, p, v = base()
        for k in range(240, 256):
            v[k] = 0.5
        self.assertEqual(exit_step(n, p, v), 257)

    def test_volume_equal_ok_and_boundary(self):
        n, p, v = base()
        v[272] = 99  # nicht in [256,272) -> kein Effekt
        self.assertEqual(exit_step(n, p, v), 288)

    def test_first_wins(self):
        n, p, v = base()
        n[272] = -1
        n[96] = -1
        self.assertEqual(exit_step(n, p, v), 97)

    def test_last_check(self):
        n, p, v = base()
        n[272] = 0
        self.assertEqual(exit_step(n, p, v), 273)

    def test_invalid(self):
        n, p, v = base()
        for args in [(n[:-1], p, v), (n, p[:-1], v), (n, p, v + [1])]:
            with self.assertRaises(ValueError):
                exit_step(*args)
        for bad in (float("nan"), float("inf")):
            m = list(n); m[5] = bad
            with self.assertRaises(ValueError):
                exit_step(m, p, v)
        q = list(p); q[3] = 0
        with self.assertRaises(ValueError):
            exit_step(n, q, v)
        w = list(v); w[3] = -1
        with self.assertRaises(ValueError):
            exit_step(n, p, w)
        with self.assertRaises(ValueError):
            exit_step(n, p, None)


if __name__ == "__main__":
    unittest.main()
