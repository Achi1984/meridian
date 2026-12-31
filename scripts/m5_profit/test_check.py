import unittest
from decimal import Decimal
from scripts.m5_profit import check


class ProfitTests(unittest.TestCase):
    def setUp(self):
        self.row = dict(closed="30", net_closed="5", ex_top3="1", profit_factor="1.31",
                        max_dd_pct="9.99", usable="True", evidence="Einzelsumme",
                        verdict="UNENTSCHIEDEN")

    def test_strict_boundaries(self):
        for key, value in (("closed", "29"), ("profit_factor", "1.3"), ("net_closed", "0"),
                           ("ex_top3", "0"), ("max_dd_pct", "10"), ("max_dd_pct", "-1")):
            with self.subTest(key=key):
                row = {**self.row, key: value}
                self.assertEqual(check.evaluate(row, Decimal(1))["failed"], key)
        self.assertEqual(check.evaluate(self.row, Decimal(0))["failed"], "net_double_cost")

    def test_no_external_evidence_is_not_a_pass(self):
        result = check.evaluate(self.row, Decimal("0.001"))
        self.assertEqual(result["failed"], "")
        self.assertEqual(result["result"], "OFFEN")
        self.assertEqual(result["missing"], "forward_independent|benchmark|review")

    def test_no_substitution_for_missing_evidence(self):
        self.row.update(profit_factor="", usable="False", net_closed="", pre_funding_only="50")
        missing = check.evaluate(self.row)["missing"].split("|")
        for key in ("net_double_cost", "usable_ledger", "profit_factor", "net_closed"):
            self.assertIn(key, missing)

    def test_pinned_inventory(self):
        rows = check.report()
        self.assertEqual(len(rows), 107)
        self.assertEqual(len({r["strategy_id"] for r in rows}), 105)
        self.assertEqual(sum(r["result"] == "OFFEN" for r in rows), 8)
        self.assertEqual({r["strategy_id"]: r["net_double_cost"] for r in rows
                          if r["net_double_cost"]}, {
            "algo-120/V12.61": "55.7617444201",
            "algo-240/V12.67": "30.4610874284",
            check.WLD: "0.7694452883",
        })
        self.assertFalse(any("longStop" in row["strategy_id"] for row in rows))

    def test_tampering(self):
        row = next(r for r in check.report() if r["strategy_id"] == check.WLD)
        trades = [r for r in check.read_csv(check.EXITS, check.EXITS_SHA)
                  if r["strategy_id"] == check.WLD]
        for patch in ({"funding_paid": "0.2"}, {"exit_ms": trades[1]["exit_ms"]},
                      {"fees": "NaN"}, {"strategy_id": "wrong"}, {"slippage": "-1"}):
            with self.assertRaises(ValueError):
                check.stress(row, [{**trades[0], **patch}] + trades[1:])
        with self.assertRaises(ValueError):
            check.stress(row, trades[:-1])
        with self.assertRaises(ValueError):
            check.read_csv(check.EXITS, check.INVENTORY_SHA)
