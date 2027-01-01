import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from entry_ref import signal

H = [10.0] * 48
L = [5.0] * 48


class T(unittest.TestCase):
    def test_breakouts(self):
        self.assertEqual(signal(H, L, 10.01, 100, 100), 1)
        self.assertEqual(signal(H, L, 4.99, 100, 100), -1)
        self.assertEqual(signal(H, L, 7, 100, 100), 0)

    def test_strict(self):
        self.assertEqual(signal(H, L, 10, 100, 100), 0)
        self.assertEqual(signal(H, L, 5, 100, 100), 0)

    def test_btc_bounds_inclusive(self):
        self.assertEqual(signal(H, L, 11, 100, 102), 1)
        self.assertEqual(signal(H, L, 11, 100, 98), 1)
        self.assertEqual(signal(H, L, 11, 100, 102.01), 0)
        self.assertEqual(signal(H, L, 11, 100, 97.99), 0)

    def test_decimal_edges(self):
        # 0.1+0.2-artige Float-Fallen: 2 % exakt
        self.assertEqual(signal(H, L, 11, 50000.1, 51000.102), 1)
        self.assertEqual(signal(H, L, 11, 50000.1, 51000.1021), 0)
        self.assertEqual(signal(H, L, 4, 3.3, 3.366), -1)
        self.assertEqual(signal(H, L, 4, 3.3, 3.3661), 0)

    def test_max_over_all_values(self):
        h = [1.0] * 47 + [20.0]
        self.assertEqual(signal(h, L, 15, 1, 1), 0)
        self.assertEqual(signal(h, L, 21, 1, 1), 1)

    def test_invalid(self):
        with self.assertRaises(ValueError):
            signal(H[:47], L, 11, 1, 1)
        with self.assertRaises(ValueError):
            signal(H, L, 11, 0, 1)


if __name__ == "__main__":
    unittest.main()
