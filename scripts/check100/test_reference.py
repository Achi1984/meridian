import unittest
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from reference import classify  # noqa: E402


class ClassifyTest(unittest.TestCase):
    def test_down(self):
        self.assertEqual(classify([100, 95, 90]), "down")

    def test_down_exact_boundary_decimal(self):
        self.assertEqual(classify([0.1, 0.09]), "down")
        self.assertEqual(classify([100, 90.0]), "down")

    def test_just_above_down_boundary_is_flat(self):
        self.assertEqual(classify([100, 90.01, 100]), "flat")

    def test_up_exact_boundary(self):
        self.assertEqual(classify([100, 110]), "up")
        self.assertEqual(classify([0.1, 0.11]), "up")

    def test_up_then_end_stays_above(self):
        self.assertEqual(classify([100, 120, 111]), "up")

    def test_reversal(self):
        self.assertEqual(classify([100, 112, 109.99]), "reversal")
        self.assertEqual(classify([100, 120, 80]), "reversal")

    def test_down_first_then_up_is_down(self):
        self.assertEqual(classify([100, 89, 120]), "down")

    def test_up_first_then_down_is_reversal(self):
        self.assertEqual(classify([100, 111, 80]), "reversal")

    def test_flat(self):
        self.assertEqual(classify([100, 105, 95, 100]), "flat")
        self.assertEqual(classify([100]), "flat")

    def test_invalid(self):
        for bad in ([], [100, 0], [100, -1], [100, float("nan")],
                    [100, float("inf")]):
            with self.assertRaises(ValueError):
                classify(bad)
        with self.assertRaises(TypeError):
            classify([100, "1"])


if __name__ == "__main__":
    unittest.main()
