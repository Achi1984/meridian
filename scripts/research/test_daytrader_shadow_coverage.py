import unittest
from copy import deepcopy

from daytrader_shadow_coverage import T0, compare


def snapshot(rows):
    study = {"registeredAt": 1, "cohorts": rows}
    return {"asOf": 10, "marketTrend": {"daytrader": {"tp1ShadowStudy": study}}}


def cohort(entry, status):
    return {"id": f"BTC-USDT-SWAP:1:{entry}", "comparison": {"status": status},
            "coverage": {"observed": 1, "missed": 0, "expected": 1, "records": []}}


class ComparisonTests(unittest.TestCase):
    def test_removed_pair_does_not_hide_new_completion(self):
        old = cohort(T0 - 1, "matched")
        current = cohort(T0, "matched")
        report = compare(snapshot([old, cohort(T0, "unmatched")]), snapshot([current]))
        changes = report["changesSincePrevious"]
        self.assertEqual(changes["beforeStart"]["missingCohorts"], [old["id"]])
        self.assertEqual(changes["sinceStart"]["newlyMatched"], [current["id"]])

    def test_equal_snapshots(self):
        data = snapshot([cohort(T0, "matched")])
        changes = compare(data, data)["changesSincePrevious"]["sinceStart"]
        self.assertFalse(any(changes.values()))

    def test_regression_excluded(self):
        row = cohort(T0, "unmatched")
        updated = deepcopy(row)
        updated["comparison"]["status"] = "matched"
        updated["coverage"].update(observed=0, expected=0)
        changes = compare(snapshot([row]), snapshot([updated]))["changesSincePrevious"]["sinceStart"]
        self.assertEqual(changes["regressedCohorts"], [row["id"]])
        self.assertEqual(changes["newlyMatched"], [])

    def test_different_registrations(self):
        current = snapshot([])
        current["marketTrend"]["daytrader"]["tp1ShadowStudy"]["registeredAt"] = 2
        with self.assertRaises(ValueError):
            compare(snapshot([]), current)
