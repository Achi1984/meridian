import unittest
from datetime import date, timedelta

from ttf141_ref import factor_history, quota_factor

START = date(2027, 1, 3)  # Sonntag


def mk(*vals):
    return [(START + timedelta(days=7 * i), v) for i, v in enumerate(vals)]


class Quota(unittest.TestCase):
    def test_two_losses(self):
        self.assertEqual(quota_factor(mk(100, 99, 98)), 0.5)

    def test_one_loss_or_recovery(self):
        self.assertEqual(quota_factor(mk(100, 99, 100)), 1.0)
        self.assertEqual(quota_factor(mk(100, 101, 99)), 1.0)
        self.assertEqual(quota_factor(mk(100, 98, 97, 98)), 1.0)

    def test_ties_are_not_losses(self):
        self.assertEqual(quota_factor(mk(100, 100, 99)), 1.0)
        self.assertEqual(quota_factor(mk(100, 99, 99)), 1.0)

    def test_short_history(self):
        self.assertEqual(quota_factor([]), 1.0)
        self.assertEqual(quota_factor(mk(100)), 1.0)
        self.assertEqual(quota_factor(mk(100, 90)), 1.0)

    def test_only_last_two_weeks_count(self):
        self.assertEqual(quota_factor(mk(90, 100, 99, 98)), 0.5)

    def test_invalid(self):
        bad = [float("nan"), float("inf"), 0, -1, None, "1", True]
        for v in bad:
            with self.subTest(v=v):
                with self.assertRaises(ValueError):
                    quota_factor(mk(100, 99, v))
        with self.assertRaises(ValueError):
            quota_factor([(date(2027, 1, 4), 1.0)])  # Montag
        with self.assertRaises(ValueError):
            quota_factor([(START, 1.0), (START + timedelta(days=14), 1.0)])
        with self.assertRaises(ValueError):
            quota_factor(list(reversed(mk(1, 2, 3))))
        with self.assertRaises(ValueError):
            quota_factor([("2027-01-03", 1.0)])
        with self.assertRaises(ValueError):
            quota_factor([5])

    def test_no_lookahead(self):
        full = mk(100, 99, 98, 99, 97, 96, 100)
        hist = factor_history(full)
        self.assertEqual(hist, [1, 1, 0.5, 1, 1, 0.5, 1])
        for i in range(len(full)):
            self.assertEqual(hist[i], factor_history(full[: i + 1])[-1])
        # Spätere Werte, auch ungültig geändert, ändern frühere Faktoren nicht
        alt = full[:4] + mk(0, 0, 0, 0, 0, 0, 0)[4:]
        self.assertEqual(factor_history(full[:4]), hist[:4])
        self.assertEqual(factor_history(alt[:4]), hist[:4])


if __name__ == "__main__":
    unittest.main()
