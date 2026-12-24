import unittest

from reference import phase


class PhaseTest(unittest.TestCase):
    def test_green(self):
        self.assertEqual(phase(0.05, 5, 10), "green")
        self.assertEqual(phase(0.01, 10, 10), "green")

    def test_red(self):
        self.assertEqual(phase(0.0, 4, 10), "red")
        self.assertEqual(phase(-0.1, 0, 10), "red")

    def test_neutral(self):
        self.assertEqual(phase(0.05, 4, 10), "neutral")
        self.assertEqual(phase(-0.05, 5, 10), "neutral")
        self.assertEqual(phase(0.0, 5, 10), "neutral")

    def test_odd_total_boundary(self):
        self.assertEqual(phase(1.0, 2, 3), "green")
        self.assertEqual(phase(1.0, 1, 3), "neutral")
        self.assertEqual(phase(-1.0, 1, 3), "red")

    def test_invalid(self):
        for args in [(0.1, 0, 0), (0.1, 1, -1), (0.1, -1, 5), (0.1, 6, 5),
                     (float("nan"), 1, 2), (float("inf"), 1, 2),
                     (None, 1, 2), (0.1, 1.5, 2), (0.1, 1, True), ("x", 1, 2)]:
            with self.subTest(args=args):
                with self.assertRaises(ValueError):
                    phase(*args)


if __name__ == "__main__":
    unittest.main()
