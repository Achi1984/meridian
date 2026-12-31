import copy
import unittest
from decimal import Decimal

from reference import MINUTE, portfolio


def book(asset, request, bid, ask, size=10):
    return {
        "asset": asset, "request": request, "asof": request, "received": request,
        "bids": [(str(Decimal(str(bid)) - i), size) for i in range(20)],
        "asks": [(str(Decimal(str(ask)) + i), size) for i in range(20)],
    }


class SharedPortfolio(unittest.TestCase):
    def setUp(self):
        self.early = MINUTE + 100
        self.late = 5 * MINUTE + 100
        self.positions = [
            dict(id="long", arm="ALGO-120", side=1, start=0, journal=self.late,
                 entry="10", nominal="250"),
            dict(id="short", arm="WLD", side=-1, start=0, journal=self.late,
                 entry="10", nominal="25"),
        ]
        self.warnings = [
            dict(position="long", at=self.early, provisional=True),
            dict(position="short", at=self.early, provisional=True),
        ]
        self.books = [
            book("ALGO", self.early + 1, 100, 101),
            book("ALGO", self.late + 1, 90, 91),
            book("WLD", self.early + 1, 100, 101),
            book("WLD", self.late + 1, 110, 111),
        ]

    def run_reference(self, until=100 * MINUTE, complete=True):
        return portfolio(self.positions, self.warnings, self.books,
                         0, 10 * MINUTE, until, complete)

    def test_exact_whole_lot_and_signed_net_in_shared_portfolio(self):
        result = self.run_reference()
        positions = result["positions"]
        self.assertEqual(positions["long"]["contracts"], 2)
        self.assertEqual(positions["short"]["contracts"], 2)
        long_delta = (Decimal(2000) - Decimal(1800)) * Decimal(".9993")
        short_delta = (Decimal(222) - Decimal(202)) * Decimal("1.0008")
        self.assertEqual(positions["long"]["comparisons"]["journal"]["strict"]["net_delta"], long_delta)
        self.assertEqual(positions["short"]["comparisons"]["journal"]["strict"]["net_delta"], short_delta)
        self.assertEqual(result["summaries"]["journal"]["strict"]["net_delta"], long_delta + short_delta)
        self.assertIsNone(result["summaries"]["15m"]["strict"]["net_delta"])

    def test_first_false_alarm_blocks_later_signal_even_with_missing_price(self):
        self.warnings[0]["classification"] = "false_alarm"
        self.warnings.insert(0, dict(position="long", at=3 * MINUTE, provisional=True))
        self.books = [b for b in self.books if not (
            b["asset"] == "ALGO" and b["request"] == self.early + 1)]
        self.books.append(book("ALGO", 3 * MINUTE + 1, 99, 100))
        result = self.run_reference()
        long = result["positions"]["long"]
        self.assertEqual(long["warning"], self.early)
        self.assertEqual(long["comparisons"]["journal"]["strict"]["early"]["status"], "no_book")
        self.assertEqual(result["summaries"]["journal"]["strict"]["paired"], 1)
        self.assertIsNone(result["summaries"]["journal"]["strict"]["net_delta"])

    def test_invalid_first_book_not_replaced(self):
        self.books[0]["bids"] = []
        self.books.append(book("ALGO", self.early + 2, 100, 101))
        result = self.run_reference()["positions"]["long"]["comparisons"]["journal"]["strict"]
        self.assertEqual(result["early"]["status"], "invalid_book")
        self.assertIsNone(result["net_delta"])

    def test_duplicate_books_and_unorderable_request(self):
        self.books.append(copy.deepcopy(self.books[0]))
        row = self.run_reference()["positions"]["long"]["comparisons"]["journal"]["strict"]
        self.assertEqual(row["status"], "paired")
        self.books[-1]["bids"][0] = ("99", 10)
        row = self.run_reference()["positions"]["long"]["comparisons"]["journal"]["strict"]
        self.assertEqual(row["early"]["status"], "ambiguous_book")
        self.books[-1]["request"] = None
        row = self.run_reference()["positions"]["long"]["comparisons"]["journal"]["strict"]
        self.assertEqual(row["early"]["status"], "invalid_book")

    def test_strict_and_60_second_diagnostic_are_separate(self):
        self.books[0] = book("ALGO", 2 * MINUTE + 1, 100, 101)
        comparisons = self.run_reference()["positions"]["long"]["comparisons"]["journal"]
        self.assertEqual(comparisons["strict"]["status"], "unavailable")
        self.assertEqual(comparisons["diagnostic"]["status"], "paired")

    def test_fixed_horizon_is_independent_even_after_journal(self):
        target = self.early + 15 * MINUTE
        self.books.append(book("ALGO", target + 1, 80, 81))
        comparisons = self.run_reference()["positions"]["long"]["comparisons"]
        self.assertEqual(comparisons["journal"]["strict"]["status"], "paired")
        self.assertEqual(comparisons["15m"]["strict"]["status"], "paired")
        self.assertNotEqual(comparisons["journal"]["strict"]["net_delta"],
                            comparisons["15m"]["strict"]["net_delta"])
        self.assertIsNone(self.run_reference()["summaries"]["15m"]["strict"]["net_delta"])

    def test_insufficient_depth_and_costs_use_multiple_levels(self):
        self.books[0] = book("ALGO", self.early + 1, 100, 101, size=1)
        row = self.run_reference()["positions"]["long"]["comparisons"]["journal"]["strict"]
        self.assertEqual(row["early"]["net"], Decimal(1990) * Decimal(".9993"))
        self.positions[0]["nominal"] = "2100"
        row = self.run_reference()["positions"]["long"]["comparisons"]["journal"]["strict"]
        self.assertEqual(row["early"]["status"], "insufficient_depth")

    def test_shared_depth_never_counted_twice(self):
        other = dict(self.positions[0], id="other", arm="ALGO-240")
        self.positions.append(other)
        self.warnings.append(dict(position="other", at=self.early, provisional=True))
        result = self.run_reference()
        for identity in ("long", "other"):
            self.assertEqual(result["positions"][identity]["comparisons"]["journal"]["strict"]["status"],
                             "shared_book")
        self.assertEqual(result["summaries"]["journal"]["strict"]["paired"], 1)
        self.assertIsNone(result["summaries"]["journal"]["strict"]["net_delta"])

    def test_shared_depth_with_an_unpaired_position_is_also_excluded(self):
        other = dict(self.positions[0], id="other", arm="ALGO-240", journal=7 * MINUTE)
        self.positions.append(other)
        self.warnings.append(dict(position="other", at=self.early, provisional=True))
        result = self.run_reference()
        self.assertEqual(result["positions"]["long"]["comparisons"]["journal"]["strict"]["status"],
                         "shared_book")
        self.assertEqual(result["positions"]["other"]["comparisons"]["journal"]["strict"]["status"],
                         "unavailable")

    def test_pending_journal_and_incomplete_warning_coverage_suppress_total(self):
        self.positions[0]["journal"] = None
        result = self.run_reference()
        self.assertEqual(result["positions"]["long"]["comparisons"]["journal"]["strict"]["status"], "pending")
        self.assertIsNone(result["summaries"]["journal"]["strict"]["net_delta"])
        self.positions[0]["journal"] = self.late
        self.assertIsNone(self.run_reference(complete=False)["summaries"]["journal"]["strict"]["net_delta"])
        self.assertFalse(self.run_reference(until=6 * MINUTE)["summaries"]["journal"]["strict"]["coverage_complete"])

    def test_first_request_and_exchange_time_must_follow_target(self):
        self.books[0]["asof"] = self.early
        row = self.run_reference()["positions"]["long"]["comparisons"]["journal"]["strict"]
        self.assertEqual(row["early"]["status"], "invalid_book")
        self.books[0]["asof"] = self.early + 1
        self.books[0]["received"] = 2 * MINUTE
        row = self.run_reference()["positions"]["long"]["comparisons"]["journal"]["strict"]
        self.assertEqual(row["early"]["status"], "invalid_book")

    def test_no_reinvestment_and_no_warning_or_unreserved_lot(self):
        before = copy.deepcopy(self.positions)
        self.positions[0]["nominal"] = "1"
        self.warnings = self.warnings[:1]
        result = self.run_reference()
        self.assertEqual(result["positions"]["short"]["status"], "no_warning")
        self.assertEqual(result["positions"]["long"]["comparisons"]["journal"]["strict"]["status"],
                         "no_reserved_lot")
        self.assertIsNone(result["summaries"]["journal"]["strict"]["net_delta"])
        before[0]["nominal"] = "1"
        self.assertEqual(self.positions, before)

    def test_zero_and_negative_nominal(self):
        self.positions[0]["nominal"] = "0"
        result = self.run_reference()
        self.assertEqual(result["positions"]["long"]["comparisons"]["journal"]["strict"]["status"],
                         "no_reserved_lot")
        self.assertIsNone(result["summaries"]["journal"]["strict"]["net_delta"])
        self.positions[0]["nominal"] = "-1"
        with self.assertRaises(ValueError):
            self.run_reference()

    def test_books_before_warning_receipt_are_not_used(self):
        receipt = self.early + MINUTE
        self.warnings[0]["at"] = receipt
        self.books.append(book("ALGO", receipt + 1, 80, 81))
        row = self.run_reference()["positions"]["long"]["comparisons"]["journal"]["strict"]
        self.assertEqual(row["early"]["request"], receipt + 1)

    def test_future_or_nonprovisional_warning_does_not_replace_first(self):
        self.warnings += [dict(position="long", at=self.early - 1, provisional=False),
                          dict(position="long", at=self.late, provisional=True)]
        self.assertEqual(self.run_reference()["positions"]["long"]["warning"], self.early)
        self.assertIsNone(self.run_reference(until=self.early)["positions"]["long"]["warning"])


if __name__ == "__main__":
    unittest.main()
