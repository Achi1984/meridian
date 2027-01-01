import os
import sys
import unittest
from decimal import Decimal as D

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from reference import classify, holm, order  # noqa: E402

LOW, HIGH = D("0.4"), D("0.6")


def c(r, r0=D("0.01"), b=D("0"), br=HIGH, pr=LOW):
    return classify(r, r0, b, b, b, b, br, pr)


class ClassifyTest(unittest.TestCase):
    def test_score_is_mean_of_four_differences(self):
        s, _ = classify(D("0.10"), D(0), D("0.02"), D("0.04"), D("0.06"), D("0.08"), HIGH, LOW)
        self.assertEqual(s, D("0.05"))

    def test_sell(self):
        self.assertEqual(c(D("-0.02")), (D("-0.02"), "sell"))

    def test_none_when_r0_not_positive(self):
        self.assertEqual(c(D("-0.02"), r0=D(0))[1], "none")

    def test_none_when_r_zero_and_weak(self):
        self.assertEqual(c(D(0), b=D("0.01"))[1], "none")

    def test_bounce(self):
        self.assertEqual(c(D("0.01"), b=D("0.02"))[1], "bounce")

    def test_control_at_zero_score(self):
        self.assertEqual(c(D(0)), (D(0), "control"))

    def test_outside(self):
        self.assertEqual(c(D("-0.02"), pr=HIGH)[1], "outside")
        self.assertEqual(c(D("-0.02"), br=D("0.49"))[1], "outside")

    def test_recovery_thresholds(self):
        self.assertEqual(c(D(0), br=D("0.5"), pr=D("0.49"))[1], "control")
        self.assertEqual(c(D(0), br=D("0.5"), pr=D("0.5"))[1], "outside")

    def test_missing(self):
        self.assertEqual(c(None), (None, "missing"))
        self.assertEqual(c(D(1), r0=None), (None, "missing"))
        self.assertEqual(classify(D(1), D(1), None, D(0), D(0), D(0), HIGH, LOW), (None, "missing"))
        self.assertEqual(c(D(1), br=None)[1], "missing")
        self.assertEqual(c(D(1), pr=None)[1], "missing")


class OrderTest(unittest.TestCase):
    rows = [("B", D("0.1")), ("A", D("-0.2")), ("D", None), ("C", D("-0.2")), ("E", D("-0.5"))]

    def test_recovery(self):
        self.assertEqual(order(self.rows, True), ["E", "A", "C", "B", "D"])

    def test_alphabetical_otherwise(self):
        self.assertEqual(order(self.rows, False), ["A", "B", "C", "D", "E"])

    def test_empty(self):
        self.assertEqual(order([], True), [])


class HolmTest(unittest.TestCase):
    def test_values(self):
        out = holm([0.01, 0.04, 0.03, 0.005])
        for a, b in zip(out, [0.03, 0.06, 0.06, 0.02]):
            self.assertAlmostEqual(a, b)

    def test_cap_and_monotone(self):
        self.assertEqual(holm([0.6, 0.9]), [1, 1])

    def test_empty(self):
        self.assertEqual(holm([]), [])


if __name__ == "__main__":
    unittest.main()
