import unittest
from decimal import Decimal as D

from dynamic131 import exit_index

N = None


def r(net, ex="1", ac="1", vo="1"):
    return (D(net), D(ex), D(ac), D(vo))


class T(unittest.TestCase):
    def test_never_active(self):
        self.assertEqual(exit_index([r("0.009"), r("0", "-1", "-1")]), 1)

    def test_single(self):
        self.assertEqual(exit_index([r("0.02", "-1", "-1")]), 0)

    def test_activation_mark_does_not_exit(self):
        rows = [r("0.01", "-1", "-1"), r("0.02"), r("0.02"), r("0.02")]
        self.assertEqual(exit_index(rows), 3)

    def test_exit_next_mark(self):
        rows = [r("0.01"), r("0.005", "0", "-1"), r("0.02"), r("0.02")]
        self.assertEqual(exit_index(rows), 2)

    def test_volume_alternative(self):
        rows = [r("0.02"), r("0.004", "-1", "1", "0.5"), r("0"), r("0")]
        self.assertEqual(exit_index(rows), 2)

    def test_signal_on_last_caps(self):
        self.assertEqual(exit_index([r("0.02"), r("0", "0", "-1")]), 1)

    def test_conditions_fail(self):
        for row in [r("0.006", "0", "-1"), r("0", "0.1", "-1"), r("0", "0", "0", "1")]:
            self.assertEqual(exit_index([r("0.02"), row, r("0.02")]), 2)

    def test_missing_or_nonfinite_skipped(self):
        bad = [(D("0"), N, D("-1"), D("0")), (D("0"), D("0"), D("NaN"), D("0")),
               (D("0"), D("0"), D("-1"), D("Infinity")), (D("0"), D("0"), D("-1"), N)]
        rows = [r("0.02")] + bad + [r("0", "0", "-1"), r("0.02"), r("0.02")]
        self.assertEqual(exit_index(rows), 6)

    def test_empty(self):
        with self.assertRaises(ValueError):
            exit_index([])


if __name__ == "__main__":
    unittest.main()
