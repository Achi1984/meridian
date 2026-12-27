"""Synthetic journal and independent terminal cases."""
from copy import deepcopy
from unittest import TestCase

from reconcile69 import verify


class ReconcileTests(TestCase):
    def setUp(self):
        rows = [[1, 41, 9999, 2, 7], [2, 38, 10000, 3, 14]]
        self.args = [10000, 14, 6, rows, [2, 5, 4999800, 5600], deepcopy(rows)]

    def test_partial_and_complete(self):
        for planned in (5, 6):
            args = deepcopy(self.args)
            args[2] = planned
            self.assertEqual(verify(*args), (2, 5, 4999800, 5600))
            self.assertEqual(args[3:], self.args[3:])

    def test_confirmed_empty(self):
        self.assertEqual(verify(1, 0, 1, [], [0]*4, []), (0, 0, 0, 0))

    def test_fee_rounded_up_per_lot(self):
        rows = [[1, 1, 1, 10, 1]]
        self.assertEqual(verify(1, 1, 10, rows, [1, 10, 1000, 10], deepcopy(rows)),
                         (1, 10, 1000, 10))
        self.assertRaises(ValueError, verify, 1, 1, 10, rows, [1, 10, 1000, 1], deepcopy(rows))

    def test_rate_extremes_and_large_amount(self):
        ticks = 2 ** 60 + 1
        for bp in (0, 10000):
            rows = [[1, 1, ticks, 1, bp]]
            totals = [1, 1, ticks * 100, ticks * 100 if bp else 0]
            self.assertEqual(verify(ticks, bp, 1, rows, totals, deepcopy(rows)), tuple(totals))

    def test_same_totals_different_identity(self):
        self.args[5][0][1] = 81
        self.assertRaises(ValueError, verify, *self.args)

    def test_zero_receipt_with_late_journal(self):
        self.assertRaises(ValueError, verify, 10000, 14, 6, [], [0]*4, self.args[5])

    def test_duplicate_and_sequence_errors_even_if_both_sources_agree(self):
        for column, bad in [(0, 1), (0, 3), (1, 41)]:
            args = deepcopy(self.args)
            args[3][1][column] = args[5][1][column] = bad
            self.assertRaises(ValueError, verify, *args)

    def test_over_limit_overfill_or_fee(self):
        for field, value in [(0, 9999), (1, 13), (2, 4)]:
            args = deepcopy(self.args)
            args[field] = value
            self.assertRaises(ValueError, verify, *args)

    def test_each_terminal_component(self):
        for field in range(4):
            args = deepcopy(self.args)
            args[4][field] += 1
            self.assertRaises(ValueError, verify, *args)

    def test_reject_equal_floats_and_booleans_in_either_source(self):
        for source in (3, 5):
            for column, value in enumerate((True, 41.0, 9999.0, 2.0, 7.0)):
                args = deepcopy(self.args)
                args[source][0][column] = value
                self.assertRaises(ValueError, verify, *args)

    def test_malformed_inputs(self):
        for field, bad in [(0, 0), (1, -1), (1, 10001), (2, False), (3, None),
                           (3, [[]]), (4, [0]), (4, [2, 5.0, 4999800, 5600]),
                           (5, [None]), (5, [[1, 2, 3, 4, -1]])]:
            args = deepcopy(self.args)
            args[field] = bad
            self.assertRaises(ValueError, verify, *args)
