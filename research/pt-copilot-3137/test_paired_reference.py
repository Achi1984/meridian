import unittest
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from decimal import Decimal as D

from paired_reference import Decision, IncompletePairing, Opportunity, compare


START = datetime(2026, 1, 5, tzinfo=timezone.utc)


def execution(key, at, net):
    return Decision(key, "EXECUTED", D(net) + 3, D(1), D(1), D(1), at)


def fixture():
    opportunities = [
        Opportunity(f"id{i}", START + timedelta(weeks=i), True) for i in range(7)
    ]
    bos = [
        execution(op.id, op.time + timedelta(hours=1), net)
        for op, net in zip(opportunities, (10, 10, -4, 1, 2, 3, 4))
    ]
    score = [Decision(op.id, "SKIP") for op in opportunities]
    score[1] = execution("id1", opportunities[1].time + timedelta(hours=1), 5)
    score[2] = execution("id2", opportunities[2].time + timedelta(hours=1), -2)
    ablation = [Decision(op.id, "SKIP") for op in opportunities]
    return opportunities, {"BOS": bos, "Score": score, "Ablation": ablation}


class PairedReferenceTests(unittest.TestCase):
    def test_base_and_double_costs_are_paired_and_skips_count(self):
        result = compare(*fixture())
        base = result["base"]
        self.assertEqual(base["arms"]["BOS"]["net"], D(26))
        self.assertEqual(base["arms"]["Score"]["net"], D(3))
        self.assertEqual(base["arms"]["Score"]["opportunities"], 7)
        self.assertEqual(base["arms"]["Score"]["trades"], 2)
        self.assertEqual(base["arms"]["Score"]["per_opportunity"], D(3) / 7)
        self.assertEqual(base["arms"]["Score"]["per_trade"], D("1.5"))
        self.assertIsNone(base["arms"]["Ablation"]["per_trade"])
        self.assertEqual(base["versus_bos"]["Score"]["net"], D(-23))
        self.assertEqual(base["versus_bos"]["Score"]["by_opportunity"]["id0"], D(-10))
        self.assertEqual(base["versus_bos"]["Ablation"]["net"], D(-26))
        stress = result["double_fees_slippage"]
        self.assertEqual(stress["arms"]["BOS"]["net"], D(12))
        self.assertEqual(stress["arms"]["Score"]["net"], D(-1))
        self.assertEqual(stress["versus_bos"]["Score"]["net"], D(-13))

    def test_fixed_ranking_drops_same_ids_and_weeks_from_every_arm(self):
        opportunities, decisions = fixture()
        result = compare(opportunities, decisions)
        self.assertEqual(result["omitted_trade_opportunity_ids"], ["id0", "id1", "id6", "id5", "id4"])
        self.assertEqual(result["omitted_weeks"], [(2026, 2), (2026, 3), (2026, 8), (2026, 7), (2026, 6)])
        for scenario in ("without_top_five_trades", "without_top_five_weeks"):
            self.assertEqual(result[scenario]["arms"]["BOS"]["net"], D(-3))
            self.assertEqual(result[scenario]["arms"]["Score"]["net"], D(-2))
            self.assertEqual(result[scenario]["versus_bos"]["Score"]["net"], D(1))
            self.assertEqual(set(result[scenario]["versus_bos"]["Score"]["by_opportunity"]), {"id2", "id3"})
        decisions["Score"][0] = execution("id0", opportunities[0].time, 999)
        changed = compare(opportunities, decisions)
        self.assertEqual(changed["omitted_trade_opportunity_ids"], result["omitted_trade_opportunity_ids"])
        self.assertEqual(changed["omitted_weeks"], result["omitted_weeks"])

    def test_week_drop_removes_all_ids_in_selected_week(self):
        opportunities, decisions = fixture()
        extra = Opportunity("extra", START + timedelta(days=1), True)
        opportunities.append(extra)
        for arm in decisions:
            decisions[arm].append(Decision(extra.id, "SKIP"))
        result = compare(opportunities, decisions)
        self.assertIn("extra", result["without_top_five_trades"]["versus_bos"]["Score"]["by_opportunity"])
        self.assertNotIn("extra", result["without_top_five_weeks"]["versus_bos"]["Score"]["by_opportunity"])

    def test_drawdown_uses_close_time_not_opportunity_or_input_order(self):
        opportunities = [Opportunity(key, START, True) for key in ("a", "b", "c")]
        rows = [
            execution("a", START + timedelta(hours=2), 10),
            execution("b", START + timedelta(hours=1), -5),
            execution("c", START + timedelta(hours=3), -4),
        ]
        decisions = {arm: list(reversed(rows)) for arm in ("BOS", "Score", "Ablation")}
        result = compare(opportunities, decisions)
        self.assertEqual(result["base"]["arms"]["BOS"]["max_drawdown"], D(5))
        self.assertEqual(result["double_fees_slippage"]["arms"]["BOS"]["max_drawdown"], D(7))
        self.assertEqual(result["without_top_five_trades"]["arms"]["BOS"]["net"], D(0))
        self.assertIsNone(result["without_top_five_trades"]["arms"]["BOS"]["per_opportunity"])

    def test_invalid_missing_or_ambiguous_pairs_never_return_results(self):
        opportunities, decisions = fixture()
        cases = []
        cases.append((opportunities + [opportunities[0]], decisions))
        cases.append(([replace(opportunities[0], valid=False)] + opportunities[1:], decisions))
        cases.append(([replace(opportunities[0], time=datetime(2027, 1, 1, tzinfo=timezone.utc))] + opportunities[1:], decisions))
        cases.append(([replace(opportunities[0], time=START.replace(tzinfo=None))] + opportunities[1:], decisions))
        cases.append((opportunities, {**decisions, "Score": decisions["Score"][:-1]}))
        cases.append((opportunities, {**decisions, "Score": decisions["Score"] + [decisions["Score"][0]]}))
        cases.append((opportunities, {**decisions, "Score": [Decision("unknown", "SKIP")] + decisions["Score"][1:]}))
        cases.append((opportunities, {**decisions, "Score": [Decision("id0", "MISSING")] + decisions["Score"][1:]}))
        cases.append((opportunities, {**decisions, "Score": [Decision("id0", "SKIP", gross=D(0))] + decisions["Score"][1:]}))
        cases.append((opportunities, {**decisions, "BOS": [replace(decisions["BOS"][0], fees=None)] + decisions["BOS"][1:]}))
        cases.append((opportunities, {**decisions, "BOS": [replace(decisions["BOS"][0], slippage=D(-1))] + decisions["BOS"][1:]}))
        cases.append((opportunities, {**decisions, "BOS": [replace(decisions["BOS"][0], gross=D("NaN"))] + decisions["BOS"][1:]}))
        cases.append((opportunities, {**decisions, "BOS": [replace(decisions["BOS"][0], close_time=START - timedelta(seconds=1))] + decisions["BOS"][1:]}))
        cases.append((opportunities, {key: value for key, value in decisions.items() if key != "Ablation"}))
        cases.append(([], {arm: [] for arm in decisions}))
        for ops, rows in cases:
            with self.subTest(ops=ops, rows=rows):
                with self.assertRaises(IncompletePairing):
                    compare(ops, rows)

    def test_funding_credit_is_not_doubled(self):
        opportunities, decisions = fixture()
        decisions["BOS"][0] = replace(decisions["BOS"][0], funding=D(-2))
        result = compare(opportunities, decisions)
        self.assertEqual(result["base"]["arms"]["BOS"]["net"], D(29))
        self.assertEqual(result["double_fees_slippage"]["arms"]["BOS"]["net"], D(15))


if __name__ == "__main__":
    unittest.main()
