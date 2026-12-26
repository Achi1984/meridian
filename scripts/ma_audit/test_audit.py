import csv
import unittest
from pathlib import Path

from audit import audit, read, reconcile


class AuditTests(unittest.TestCase):
    def setUp(self):
        self.data = read()
        self.rows = self.data["ledger_71"]
        self.signals = self.data["signals"]

    def test_snapshot(self):
        result = audit(self.data)
        self.assertEqual(len(result), 16)
        self.assertEqual(sum(r["audit"] == "summary_except_dd" for r in result), 12)
        self.assertEqual(sum(r["role"] == "primary" for r in result), 1)
        self.assertEqual(result[9]["empty_draws"], 12)
        with Path(__file__).with_name("trials.csv").open() as f:
            self.assertEqual(list(csv.DictReader(f)),
                             [{k: str(v) for k, v in r.items()} for r in result])

    def test_capacity(self):
        [(key, active)] = reconcile(self.signals, self.rows)
        self.assertEqual(key[1], "1000BEERUSDT")
        self.assertEqual(len(active), 4)

    def test_duplicate(self):
        with self.assertRaisesRegex(ValueError, "duplicate trade"):
            reconcile(self.signals, self.rows + self.rows[:1])

    def test_missing(self):
        with self.assertRaisesRegex(ValueError, "missing trade"):
            reconcile(self.signals, self.rows[1:])

    def test_bad_rows(self):
        for field, value in [("fees", "-1"), ("funding", "0"), ("slots", "2"),
                             ("net", "NaN"), ("net", "1"), ("hour", "121"),
                             ("day", "2020-12-01"), ("side", "1")]:
            with self.subTest(field=field), self.assertRaises(ValueError):
                reconcile(self.signals, [dict(self.rows[0], **{field: value})] + self.rows[1:])

    def test_omitted_diagnostic(self):
        self.data["results"].pop()
        with self.assertRaisesRegex(ValueError, "inventory"):
            audit(self.data)

    def test_wrong_bound(self):
        self.data["results"][0]["low90"] = "0.5"
        with self.assertRaisesRegex(ValueError, "low90"):
            audit(self.data)

    def test_best_winners(self):
        self.data["results"][0]["ex_pct"] = "0"
        with self.assertRaisesRegex(ValueError, "ex_pct"):
            audit(self.data)
