"""Run with python -B -m unittest discover -s scripts/m17/acceptance_2536."""
import csv
import io
import unittest
from unittest.mock import patch

import audit


class Acceptance(unittest.TestCase):
    def setUp(self):
        self.raw = audit.read_source()
        self.rows = list(csv.reader(io.StringIO(self.raw.decode())))

    def rejected(self, reason):
        output = io.StringIO()
        csv.writer(output, lineterminator="\n").writerows(self.rows)
        with self.assertRaisesRegex(ValueError, reason):
            audit.inspect(output.getvalue().encode())

    def test_published(self):
        results = audit.inspect(self.raw)
        self.assertEqual(len(results), 10)
        self.assertTrue(all("BLOCK" in r and "combined_stress" in r for r in results))
        self.assertIn("ETH-USDT-surge n=119 stress_ex5_mean=-0.1164%", results[6])

    def test_missing_rule(self):
        self.rows.pop()
        self.rejected("coverage")

    def test_duplicate_rule(self):
        self.rows[2] = self.rows[1]
        self.rejected("duplicate")

    def test_duplicate_id(self):
        self.rows[2][audit.HEADER.index("id")] = self.rows[1][audit.HEADER.index("id")]
        self.rejected("duplicate")

    def test_changed_spec(self):
        self.rows[1][audit.HEADER.index("condition")] = "changed"
        self.rejected("identity mismatch")

    def test_invalid_metric(self):
        for value, reason in [("", "missing"), ("NaN", "nonfinite"), ("inf", "nonfinite"), ("-inf", "nonfinite")]:
            with self.subTest(value=value):
                self.rows[1][audit.HEADER.index("posthoc_stress_ex5_sum")] = value
                self.rejected(reason)

    def test_changed_finite_result(self):
        self.rows[1][audit.HEADER.index("posthoc_stress_ex5_sum")] = "1.0"
        self.rejected("published CSV changed")

    def test_cutoff_before_io(self):
        with patch.object(audit, "datetime") as clock, patch.object(audit, "CSV") as source:
            clock.now.return_value.year = 2027
            with self.assertRaises(SystemExit):
                audit.read_source()
            source.read_bytes.assert_not_called()
