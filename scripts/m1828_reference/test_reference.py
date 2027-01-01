import sys
import unittest
from decimal import Decimal as D
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from reference import flags, holm, risk_return  # noqa: E402


class Flags(unittest.TestCase):
    def test_distribution(self):
        self.assertEqual(flags("0", "0.4", "0.6", "1", "-0.01", "0.1"),
                         [True, False, False, False, False, False])

    def test_accumulation_and_weak(self):
        self.assertEqual(flags("-0.02", "0.45", "0.4", "1", "0.01", "0.5"),
                         [False, True, True, True, False, False])

    def test_sector_and_recovery(self):
        r = flags("0.01", "0.5", "0.4", "-1", "0", "0.8")
        self.assertEqual(r, [False, False, False, False, True, True])

    def test_missing(self):
        r = flags(None, "0.6", "0.5", None, None, None)
        self.assertEqual(r, [None, None, None, None, None, False])
        self.assertEqual(flags(None, None, None, None, None, None), [None] * 6)

    def test_recovery_needs_prior_below(self):
        self.assertFalse(flags("0", "0.6", "0.5", "0", "0", "0")[5])


class Risk(unittest.TestCase):
    def test_long_short(self):
        self.assertEqual(risk_return("0.02", "0.1", "0.001", 1), D("0.02") / D("0.1019"))
        self.assertEqual(risk_return("0.02", "0.1", "0.001", -1), D("0.02") / D("0.1021"))
        self.assertEqual(risk_return("-0.02", "0.1", "0", 1), D("-0.2"))

    def test_bad_side(self):
        with self.assertRaises(ValueError):
            risk_return(1, 1, 0, 0)


class Holm(unittest.TestCase):
    def test_basic(self):
        r = holm([0.01, 0.04, 0.03, 0.005])
        for a, b in zip(r, [0.03, 0.06, 0.06, 0.02]):
            self.assertAlmostEqual(a, b)

    def test_cap_and_empty(self):
        self.assertEqual(holm([]), [])
        self.assertEqual(holm([0.6, 0.9]), [1, 1])


if __name__ == "__main__":
    unittest.main()
