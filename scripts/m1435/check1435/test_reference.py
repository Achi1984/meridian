import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from reference import decompose  # noqa: E402


class DecomposeTest(unittest.TestCase):
    def test_mixed(self):
        base = {"a": 10.0, "b": -4.0, "c": 6.0}
        variant = {"b": -1.0, "c": 6.0, "d": 3.0}
        r = decompose(base, variant)
        self.assertAlmostEqual(r["removed"], -10.0)
        self.assertAlmostEqual(r["added"], 3.0)
        self.assertAlmostEqual(r["resized"], 3.0)
        self.assertAlmostEqual(r["delta"], -4.0)

    def test_sum_identity(self):
        base = {"a": 1.5, "b": -2.25, "c": 7.0}
        variant = {"a": 2.0, "c": 5.0, "x": -1.0, "y": 4.0}
        r = decompose(base, variant)
        self.assertAlmostEqual(r["removed"] + r["added"] + r["resized"], r["delta"])

    def test_identical_and_empty(self):
        t = {"a": 1.0, "b": 2.0}
        self.assertEqual(decompose(t, dict(t)),
                         {"removed": 0.0, "added": 0.0, "resized": 0.0, "delta": 0.0})
        r = decompose({}, {})
        self.assertEqual(r["delta"], 0.0)

    def test_loss_removed_is_positive(self):
        r = decompose({"a": -5.0}, {})
        self.assertAlmostEqual(r["removed"], 5.0)
        self.assertAlmostEqual(r["delta"], 5.0)


if __name__ == "__main__":
    unittest.main()
