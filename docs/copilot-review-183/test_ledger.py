import unittest

from ledger import DAY, LIMIT, verify


START = 1704068100000


def exit_slice(entry, exit_, symbol, qty, price_in, price_out, bp=7, funding=0.0):
    fees = qty * (price_in + price_out) * bp / 10000
    net = qty * (price_out - price_in) - fees - funding
    return {
        "entry": entry,
        "exit": exit_,
        "symbol": symbol,
        "qty": qty,
        "price_in": price_in,
        "price_out": price_out,
        "fees": fees,
        "funding": funding,
        "net": net,
    }


class LedgerTests(unittest.TestCase):
    def test_algo_partial_exits_and_rotation(self):
        rows = [
            exit_slice(START, START + 3600000, "ALGO", 10, 10, 11, funding=0.2),
            exit_slice(START, START + 7200000, "ALGO", 10, 10, 12, funding=-0.1),
            exit_slice(START, START + DAY, "ADA", 40, 10, 11),
        ]
        count, net = verify(rows, 7)
        self.assertEqual(count, 2)
        self.assertAlmostEqual(net, sum(row["net"] for row in rows), places=10)

    def test_accepts_exit_before_same_time_reentry(self):
        first = exit_slice(START, START + DAY, "ALGO", 10, 10, 11)
        second = exit_slice(START + DAY, START + 2 * DAY, "ALGO", 10, 11, 12)
        self.assertEqual(verify([second, first], 7)[0], 2)

    def test_fourteen_basis_points_and_empty_input(self):
        row = exit_slice(START, START + DAY, "ADA", 10, 10, 11, bp=14)
        self.assertEqual(verify([row], 14)[0], 1)
        self.assertEqual(verify([], 14), (0, 0.0))

    def test_rejects_cost_or_net_mismatch(self):
        row = exit_slice(START, START + DAY, "ADA", 10, 10, 11)
        bad_fee = dict(row, fees=row["fees"] + 0.01)
        bad_net = dict(row, net=row["net"] + 0.01)
        for invalid in ([bad_fee], [bad_net]):
            with self.subTest(invalid=invalid):
                with self.assertRaises(ValueError):
                    verify(invalid, 7)

    def test_rejects_invalid_time_symbol_and_long_side(self):
        valid = exit_slice(START, START + DAY, "ADA", 10, 10, 11)
        invalid_rows = [
            dict(valid, entry=START + 1),
            dict(valid, exit=valid["entry"]),
            dict(valid, exit=LIMIT),
            dict(valid, symbol="BTC"),
            dict(valid, side="short"),
            exit_slice(START, START + DAY, "ALGO", 10, 10, 11) | {"qty": -10},
        ]
        for row in invalid_rows:
            with self.subTest(row=row):
                with self.assertRaises(ValueError):
                    verify([row], 7)
        for bp in (9, 7.0, True):
            with self.subTest(bp=bp), self.assertRaises(ValueError):
                verify([valid], bp)

    def test_rejects_nonfinite_or_non_numeric_values(self):
        valid = exit_slice(START, START + DAY, "ADA", 10, 10, 11)
        for field, value in (("qty", float("inf")), ("funding", True),
                             ("net", "1.0"), ("entry", float(START))):
            with self.subTest(field=field):
                with self.assertRaises(ValueError):
                    verify([dict(valid, **{field: value})], 7)

    def test_rejects_overlapping_entries_in_each_sleeve(self):
        algo = [
            exit_slice(START, START + 2 * DAY, "ALGO", 10, 10, 11),
            exit_slice(START + DAY, START + 3 * DAY, "ALGO", 10, 11, 12),
        ]
        rotations = [
            exit_slice(START, START + DAY, "ADA", 10, 10, 11),
            exit_slice(START, START + DAY, "DOGE", 10, 10, 11),
        ]
        for invalid in (algo, rotations):
            with self.subTest(invalid=invalid):
                with self.assertRaises(ValueError):
                    verify(invalid, 7)

    def test_includes_fee_reserve_in_sleeve_limit(self):
        row = exit_slice(START, START + DAY, "ALGO", 50, 10, 11)
        with self.assertRaisesRegex(ValueError, "sleeve budget"):
            verify([row], 7)

    def test_eth_entry_reserve_uses_entry_fee_only(self):
        entry = 1706746500000
        qty = 500 / 1.0007
        fees = qty * 0.0014
        row = {
            "entry": entry,
            "exit": entry + DAY,
            "symbol": "ETH",
            "qty": qty,
            "price_in": 1.0,
            "price_out": 1.0,
            "fees": fees,
            "funding": 0,
            "net": -fees,
        }
        self.assertEqual(verify([row], 7)[0], 1)

        row_over = dict(row)
        row_over["qty"] = qty + 1e-6
        row_over["fees"] = row_over["qty"] * 0.0014
        row_over["net"] = -row_over["fees"]
        with self.assertRaisesRegex(ValueError, "sleeve budget"):
            verify([row_over], 7)

    def test_sizes_new_entry_from_realized_balance(self):
        losing = exit_slice(START, START + DAY, "ALGO", 40, 10, 0.1)
        next_entry = exit_slice(START + DAY, START + 2 * DAY, "ALGO", 40, 10, 11)
        with self.assertRaisesRegex(ValueError, "sleeve budget"):
            verify([losing, next_entry], 7)

    def test_requires_algo_ten_unit_lots_and_consistent_entry(self):
        invalid_lot = exit_slice(START, START + DAY, "ALGO", 9, 10, 11)
        with self.assertRaisesRegex(ValueError, "ALGO lot"):
            verify([invalid_lot], 7)
        inconsistent = [
            exit_slice(START, START + 3600000, "ALGO", 10, 10, 11),
            exit_slice(START, START + 7200000, "ALGO", 10, 10.1, 11),
        ]
        with self.assertRaisesRegex(ValueError, "inconsistent entry"):
            verify(inconsistent, 7)


if __name__ == "__main__":
    unittest.main()
