import unittest
from dataclasses import replace
from datetime import timedelta, timezone
from decimal import Decimal

from forward_weeks import (
    FrozenRules, MINUTE, Observation, paired_weeks, SLOTS_PER_WEEK, START, WEEK,
)


RULES = FrozenRules(START - MINUTE, "u-frozen", "g-frozen")


def observations(weeks=1):
    return {
        arm: [
            Observation(START + i * MINUTE, START + i * MINUTE, rule_id, value)
            for i in range(SLOTS_PER_WEEK * weeks)
        ]
        for arm, rule_id, value in (
            ("U", RULES.u_id, Decimal("-1")),
            ("G", RULES.g_id, Decimal("2")),
        )
    }


class ForwardWeekTests(unittest.TestCase):
    def test_complete_weeks_include_negative_results_and_exact_boundaries(self):
        result = paired_weeks(RULES, observations(2), START + 2 * WEEK)
        self.assertEqual(len(result), 2)
        for i, week in enumerate(result):
            self.assertTrue(week["complete"])
            self.assertEqual(week["as_of"], START + 2 * WEEK)
            self.assertEqual(week["rules"], RULES)
            self.assertEqual((week["start"], week["end"]),
                             (START + i * WEEK, START + (i + 1) * WEEK))
            self.assertEqual(week["totals"], {"U": Decimal(-SLOTS_PER_WEEK),
                                               "G": Decimal(2 * SLOTS_PER_WEEK)})
            self.assertEqual(week["difference_u_minus_g"], Decimal(-3 * SLOTS_PER_WEEK))

    def test_missing_duplicate_shifted_and_unequal_dates_fail_closed(self):
        for kind in ("missing", "duplicate", "shifted", "unequal"):
            with self.subTest(kind=kind):
                data = observations()
                if kind == "missing":
                    data["U"].pop(2)
                    data["G"].pop(2)
                elif kind == "duplicate":
                    data["U"].append(data["U"][2])
                elif kind == "shifted":
                    for arm in data:
                        data[arm][2] = replace(data[arm][2], at=data[arm][2].at + timedelta(seconds=1))
                else:
                    data["G"][2] = replace(data["G"][2], at=data["G"][3].at)
                week = paired_weeks(RULES, data, START + WEEK)[0]
                self.assertFalse(week["complete"])
                self.assertIsNone(week["totals"])
                self.assertIsNone(week["difference_u_minus_g"])
                if kind == "unequal":
                    self.assertIn("unpaired", week["errors"])

    def test_all_closed_weeks_count_even_when_entire_week_is_absent(self):
        result = paired_weeks(RULES, observations(), START + 2 * WEEK + MINUTE)
        self.assertEqual(len(result), 2)
        self.assertTrue(result[0]["complete"])
        self.assertFalse(result[1]["complete"])
        self.assertEqual(result[1]["errors"], ["G:missing", "U:missing"])
        self.assertEqual(paired_weeks(RULES, {"U": [], "G": []}, START + WEEK - MINUTE), [])

    def test_rules_and_time_evidence_are_required(self):
        for invalid in (
            replace(RULES, recorded_at=START),
            replace(RULES, recorded_at=START.replace(tzinfo=None)),
            replace(RULES, u_id=""),
        ):
            with self.subTest(rules=invalid), self.assertRaises(ValueError):
                paired_weeks(invalid, {"U": [], "G": []}, START + WEEK)
        data = observations()
        data["U"][0] = replace(data["U"][0], rule_id="changed")
        data["G"][1] = replace(data["G"][1], recorded_at=START)
        data["G"][2] = replace(data["G"][2], recorded_at=START + WEEK + MINUTE)
        week = paired_weeks(RULES, data, START + WEEK)[0]
        self.assertIn("U:rules", week["errors"])
        self.assertIn("G:recorded_at", week["errors"])

    def test_reject_invalid_timestamps_values_and_periods(self):
        for at in (START.replace(tzinfo=None), START.astimezone(timezone(timedelta(hours=1))),
                   START - MINUTE, START + WEEK):
            with self.subTest(at=at), self.assertRaises(ValueError):
                data = observations()
                data["U"][0] = replace(data["U"][0], at=at)
                paired_weeks(RULES, data, START + WEEK)
        for value in (Decimal("NaN"), Decimal("Infinity"), 1.0,
                      Decimal("1e18"), Decimal("1e-19"), Decimal("1e999999")):
            with self.subTest(value=value), self.assertRaises(ValueError):
                data = observations()
                data["U"][0] = replace(data["U"][0], value=value)
                paired_weeks(RULES, data, START + WEEK)
        with self.assertRaises(ValueError):
            paired_weeks(RULES, {"U": [], "G": []}, START - MINUTE)
        with self.assertRaises(ValueError):
            paired_weeks(RULES, {"U": []}, START + WEEK)

    def test_exact_sum_even_with_small_and_large_values(self):
        data = observations()
        data["U"] = [replace(item, value=Decimal("0.0000000001"))
                     for item in data["U"]]
        data["U"][0] = replace(data["U"][0], value=Decimal("1e17"))
        week = paired_weeks(RULES, data, START + WEEK)[0]
        self.assertEqual(week["totals"]["U"], Decimal("100000000000000000.0000010079"))


if __name__ == "__main__":
    unittest.main()
