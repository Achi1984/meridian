import unittest
from decimal import Decimal

from execution_proof import (
    InvalidEvidence,
    Unscorable,
    evaluate_round_trip,
    select_first_complete_book,
)


def book(timestamp, bids, asks):
    return {"timestamp": timestamp, "bids": bids, "asks": asks}


class ExecutionProofTests(unittest.TestCase):
    def test_selects_first_complete_book_strictly_after_receipt(self):
        selected = select_first_complete_book(
            10,
            20,
            30,
            [
                book(25, [[99, 2]], [[101, 2]]),
                book(31, [[99, 2]], []),
                book(32, [[99, 2]], [[101, 2]]),
                book(33, [[98, 2]], [[102, 2]]),
            ],
        )
        self.assertEqual(selected.timestamp, 32)

    def test_rejects_missing_or_ambiguous_time_order(self):
        with self.assertRaises(InvalidEvidence):
            select_first_complete_book(10, 20, None, [])
        with self.assertRaises(InvalidEvidence):
            select_first_complete_book(20, 20, 30, [])
        with self.assertRaises(InvalidEvidence):
            select_first_complete_book(
                10, 20, 30,
                [book(32, [[99, 2]], [[101, 2]]), book(31, [[99, 2]], [[101, 2]])],
            )
        with self.assertRaises(Unscorable):
            select_first_complete_book(10, 20, 30, [book(31, [[99, 2]], [])])

    def test_long_consumes_multiple_ask_and_bid_levels_with_single_costs(self):
        result = evaluate_round_trip(
            final_input_at=10,
            signal_at=20,
            entry_received_at=30,
            entry_books=[
                book(31, [[99, 1], [98, 2]], [[100, 1], [102, 2]]),
            ],
            exit_received_at=40,
            exit_books=[
                book(41, [[104, 1], [102, 2]], [[105, 3]]),
            ],
            side="long",
            quantity="2",
            fee_rate="0.01",
            funding_rate="0.02",
        )
        self.assertEqual(result.entry.notional, Decimal("202"))
        self.assertEqual(result.exit.notional, Decimal("206"))
        self.assertEqual(result.gross_pnl, Decimal("4"))
        self.assertEqual(result.entry_fee, Decimal("2.02"))
        self.assertEqual(result.exit_fee, Decimal("2.06"))
        self.assertEqual(result.funding_pnl, Decimal("-4.04"))
        self.assertEqual(result.net_pnl, Decimal("-4.12"))

    def test_short_has_opposite_funding_and_round_trip_direction(self):
        result = evaluate_round_trip(
            final_input_at=10,
            signal_at=20,
            entry_received_at=30,
            entry_books=[book(31, [[100, 1], [98, 1]], [[101, 2]])],
            exit_received_at=40,
            exit_books=[book(41, [[95, 2]], [[96, 1], [98, 1]])],
            side="short",
            quantity=2,
            fee_rate=0,
            funding_rate="0.01",
        )
        self.assertEqual(result.entry.notional, Decimal("198"))
        self.assertEqual(result.exit.notional, Decimal("194"))
        self.assertEqual(result.gross_pnl, Decimal("4"))
        self.assertEqual(result.funding_pnl, Decimal("1.98"))
        self.assertEqual(result.net_pnl, Decimal("5.98"))

    def test_insufficient_depth_does_not_return_a_score(self):
        with self.assertRaises(Unscorable):
            evaluate_round_trip(
                final_input_at=10,
                signal_at=20,
                entry_received_at=30,
                entry_books=[book(31, [[99, 1]], [[101, 1]])],
                exit_received_at=40,
                exit_books=[book(41, [[100, 1]], [[101, 1]])],
                side="long",
                quantity=2,
                fee_rate=0,
                funding_rate=0,
            )

    def test_rejects_invalid_book_values_and_exit_ordering(self):
        with self.assertRaises(InvalidEvidence):
            select_first_complete_book(
                10, 20, 30, [book(31, [[99, "NaN"]], [[101, 1]])]
            )
        with self.assertRaises(InvalidEvidence):
            evaluate_round_trip(
                final_input_at=10,
                signal_at=20,
                entry_received_at=30,
                entry_books=[book(31, [[99, 1]], [[101, 1]])],
                exit_received_at=31,
                exit_books=[book(32, [[99, 1]], [[101, 1]])],
                side="long",
                quantity=1,
                fee_rate=0,
                funding_rate=0,
            )

    def test_extreme_finite_values_are_unscorable_not_an_arithmetic_exception(self):
        with self.assertRaises(Unscorable):
            evaluate_round_trip(
                final_input_at=10,
                signal_at=20,
                entry_received_at=30,
                entry_books=[
                    book(31, [["9e998", "1e999999"]], [["1e999", "1e999999"]])
                ],
                exit_received_at=40,
                exit_books=[book(41, [[1, 1]], [[2, 1]])],
                side="long",
                quantity="1e999999",
                fee_rate=0,
                funding_rate=0,
            )

    def test_underflowed_positive_fill_is_unscorable(self):
        with self.assertRaises(Unscorable):
            evaluate_round_trip(
                final_input_at=10,
                signal_at=20,
                entry_received_at=30,
                entry_books=[
                    book(
                        31,
                        [["9e-999999", "1e-999999"]],
                        [["1e-999998", "1e-999999"]],
                    )
                ],
                exit_received_at=40,
                exit_books=[book(41, [[1, 1]], [[2, 1]])],
                side="long",
                quantity="1e-999999",
                fee_rate=0,
                funding_rate=0,
            )

    def test_subnormal_positive_fill_is_unscorable(self):
        with self.assertRaises(Unscorable):
            evaluate_round_trip(
                final_input_at=10,
                signal_at=20,
                entry_received_at=30,
                entry_books=[
                    book(
                        31,
                        [["9e-1000001", 1]],
                        [["1e-1000000", 1]],
                    )
                ],
                exit_received_at=40,
                exit_books=[book(41, [[1, 1]], [[2, 1]])],
                side="long",
                quantity=1,
                fee_rate=0,
                funding_rate=0,
            )


if __name__ == "__main__":
    unittest.main()
