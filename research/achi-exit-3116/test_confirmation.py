import unittest
from unittest.mock import patch

from confirmation import Confirmation, compare, matrix, net, signal
from phase import INDICES


class TestConfirmation(unittest.TestCase):
    def test_tight_stop_waits_until_two_breaches(self):
        state, first = Confirmation(150, True).close(147, False)
        self.assertFalse(first)
        self.assertTrue(state.close(147, False)[1])

    def test_wide_stop_never_waits(self):
        for state in (Confirmation(), Confirmation(100, True)):
            self.assertTrue(state.close(95, False)[1])

    def test_recovery_clears_confirmation_not_protection(self):
        state = Confirmation(150, True)
        for price in (147, 149, 147):
            state, exit_now = state.close(price, False)
            self.assertFalse(exit_now)
            self.assertTrue(state.tightened)
        self.assertTrue(state.close(147, False)[1])

    def test_index_delay_and_fixed_horizon(self):
        self.assertEqual(signal("reversal", INDICES["down"]), 5)
        self.assertEqual(signal("recovery", INDICES["down"]), 8)
        self.assertEqual(signal("reversal", INDICES["missing"]), 6)
        for future in (None, 1, 500):
            self.assertEqual(signal("reversal", (101, 100, 99) + (future,)*5), 5)

    def test_next_open_includes_price_gap_and_both_costs(self):
        for stress in (1, 2):
            rate = stress * 0.0025
            self.assertAlmostEqual(float(net("weak", 3, stress)), 930*(1-rate)/(1+rate)-1000)
        for bad in (True, 3, 0):
            with self.assertRaises(ValueError):
                net("weak", 3, bad)

    def test_full_cross_and_fail_closed(self):
        for stress in (1, 2):
            rows = matrix(stress)
            self.assertEqual(len(rows), 36)
            for rule in ("phase", "wide"):
                counts, _, _, low, high = compare(rows, rule)
                self.assertEqual(sum(counts), 36)
                self.assertLessEqual(low, high)
            rows.popitem()
            with self.assertRaises(ValueError):
                compare(rows, "phase")
        with patch("confirmation.phase_exit") as fake:
            fake.return_value.signal = 1
            fake.return_value.net = 9999
            with self.assertRaises(ValueError):
                matrix(1)
