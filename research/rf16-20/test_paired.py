"""Synthetic regressions for the fixed RF18–20 comparison only."""
from copy import deepcopy
from datetime import datetime, timedelta, timezone
from decimal import Decimal, localcontext, ROUND_UP
from fractions import Fraction
import unittest

import paired as p


def opp(i, decision=None, failures=(), *, event_id=None, side="LONG", strategy_family="OTHER", strategy_id="synthetic-fixed"):
    decision = decision or datetime(2026, 1, 5, 0, tzinfo=timezone.utc) + timedelta(days=7*i)
    d, entry, end = decision, decision+timedelta(hours=1), decision+timedelta(hours=25)
    checks = dict.fromkeys(p.REQUIRED, p.PASS)
    checks.update(dict(failures))
    return {"opportunity_id": f"o{i}", "asset_id": f"asset{i}", "instrument_id": f"linear{i}",
            "strategy_id": strategy_id, "strategy_family": strategy_family, "venue": "OKX", "side": side, "event_id": event_id,
            "decision_at": d.isoformat(), "entry_at": entry.isoformat(), "exit_at": end.isoformat(),
            "gate_known_at": d.isoformat(), "gate_receipt_sha256": "a"*64, "checks": checks,
            "unit": "USDT", "notional_usdt": 1000, "risk_usdt": 10}


def freeze(rows):
    return p.freeze(rows, strategy_id=rows[0]["strategy_id"], strategy_family=rows[0]["strategy_family"], venue="OKX",
                    frozen_at="2025-12-01T00:00:00Z", notional_usdt=1000,
                    risk_usdt=10, roster_complete=True, synthetic_only=True)


def outcome(row, exit_mid=100, *, status="KNOWN", fees=0, funding_rates=()):
    receipt = {k: row[k] for k in ("opportunity_id","asset_id","strategy_id","strategy_family","event_id","venue","instrument_id","side",
                                  "unit","notional_usdt","risk_usdt","entry_at","exit_at")}
    receipt.update({"synthetic_only":True,"status":status,"known_at":row["exit_at"]})
    if status != "KNOWN":
        return {**receipt,"unavailable_reason":"synthetic missing price receipt"}
    start, end = datetime.fromisoformat(row["entry_at"]), datetime.fromisoformat(row["exit_at"])
    settlements = []
    for i,rate in enumerate(funding_rates):
        t = start+timedelta(hours=1+i*8)
        settlements.append({"settlement_at":t.isoformat(),"known_at":t.isoformat(),
                            "venue":row["venue"],"instrument_id":row["instrument_id"],
                            "rate_kind":"REALIZED","rate_unit":"FRACTION","rate":rate,"unit":"USDT","mark_price_usdt":100})
    return {**receipt,"known_at":end.isoformat(),"price_basis":"MID_TO_MID_BEFORE_EXECUTION_AND_FUNDING",
            "entry_mid_usdt":100,"exit_mid_usdt":exit_mid,
            "entry_fee_usdt":fees,"exit_fee_usdt":0,"entry_spread_slippage_usdt":0,"exit_spread_slippage_usdt":0,
            "funding_schedule_complete":True,"expected_settlement_at":[s["settlement_at"] for s in settlements],
            "funding_settlements":settlements}


def evaluate(rows, receipts):
    m = freeze(rows)
    return p.evaluate(m,receipts,expected_manifest_sha256=m["manifest_sha256"],synthetic_only=True)


class PairedTests(unittest.TestCase):
    def assert_money(self, value, expected):
        self.assertEqual(Decimal(value),Decimal(str(expected)))

    def test_fixed_pair_pass_same_outcome_and_adverse_stress(self):
        r = opp(0)
        report = evaluate([r], [outcome(r,110,fees=10,funding_rates=(-.01,.02))])
        econ=report["rows"][0]["economics"]
        self.assert_money(econ["gross_price_usdt"],100)
        self.assert_money(econ["favorable_funding_usdt"],10)
        self.assert_money(econ["adverse_funding_usdt"],20)
        self.assert_money(econ["base_net_usdt"],80)
        self.assert_money(econ["double_adverse_net_usdt"],50)
        self.assert_money(report["additive_diagnostics"]["delta_base_usdt"],0)
        self.assertEqual(report["evidence_status"],"SYNTHETIC_DIAGNOSTIC_ONLY")
        self.assertFalse(report["actual_pnl_available"])
        self.assertFalse(report["execution_authorized"])
        self.assertFalse(report["portfolio_backtest_available"])
        self.assertFalse(report["real_data_admissible"])
        self.assertFalse(report["preregistration_proven"])
        self.assertFalse(report["eligible_for_research"])
        self.assertTrue(report["risk_budget_pass"])

    def test_short_signed_funding_and_fixed_risk_breach(self):
        row=opp(0,side="SHORT")
        a=evaluate([row],[outcome(row,103,funding_rates=(.01,-.02))])
        x=a["rows"][0]
        self.assert_money(x["economics"]["base_net_usdt"],-40)
        self.assert_money(x["economics"]["double_adverse_net_usdt"],-60)
        self.assertTrue(x["stressed_loss_breaches_fixed_risk"])
        self.assertEqual(a["evidence_status"],"INSUFFICIENT_EVIDENCE")
        self.assertFalse(a["risk_budget_pass"])
        self.assertEqual(a["risk_breach_opportunity_ids"],["o0"])
        self.assertEqual(a["risk_breach_overlay_count"],1)
        self.assertEqual(a["matched_known_opportunities"],1)
        self.assertEqual(x["comparable_gate"],p.PASS)
        self.assert_money(a["additive_diagnostics"]["overlay_double_adverse_usdt"],-60)

    def test_known_kill_primary_and_overlap_attribution(self):
        a,b,c=(opp(0,failures=(("funding",p.KILL),("liquidity",p.KILL))),
               opp(1,failures=(("funding",p.KILL),)),opp(2))
        report=evaluate([a,b,c],[outcome(a,95),outcome(b,102),outcome(c,101)])
        d=report["additive_diagnostics"]
        self.assert_money(d["baseline_base_usdt"],-20)
        self.assert_money(d["overlay_base_usdt"],10)
        self.assert_money(d["delta_base_usdt"],30)
        attr=d["filter_attribution"]
        by_check=attr["exclusive_leave_one_out_effects"]
        self.assertEqual(by_check["funding"]["total_rejections_involving_check"],2)
        self.assertEqual(by_check["funding"]["exclusive_rejections"],1)
        self.assert_money(by_check["funding"]["exclusive_delta_base_usdt"],-20)
        self.assertEqual(by_check["liquidity"]["exclusive_rejections"],0)
        self.assertEqual(sum(r["opportunities"] for r in attr["joint_rejection_sets"]),2)
        self.assert_money(sum(Decimal(r["delta_base_usdt"]) for r in attr["joint_rejection_sets"]),30)

    def test_unknown_warn_no_avoidance_credit_or_modeled_trade_even_when_kill(self):
        a=opp(0,failures=(("funding",p.KILL),("data",p.UNAVAILABLE)))
        b=opp(1,failures=(("funding",p.WARN),))
        c=opp(2,failures=(("funding",p.KILL),))
        report=evaluate([a,b,c],[outcome(a,50),outcome(b,50),outcome(c,99)])
        self.assertEqual(report["evidence_status"],"INSUFFICIENT_EVIDENCE")
        self.assertEqual(report["registered_opportunities"],3)
        self.assertEqual(report["known_baseline_outcomes"],3)
        self.assertEqual(report["known_overlay_outcomes"],0)
        self.assertEqual(report["matched_known_opportunities"],1)
        self.assertEqual(report["rows"][0]["rf15_verdict"],p.KILL)
        self.assertEqual(report["rows"][0]["comparable_gate"],p.UNAVAILABLE)
        self.assertEqual(report["exclusion_counts"],{"gate_unavailable":1,"gate_warn":1})
        d=report["additive_diagnostics"]
        self.assertEqual(d["scope"],"incomplete_known_subset_only")
        self.assert_money(d["delta_base_usdt"],10)

    def test_explicit_missing_outcome_keeps_denominator(self):
        a,b=opp(0),opp(1,failures=(("funding",p.KILL),))
        result=evaluate([a,b],[outcome(a,101),outcome(b,status=p.UNAVAILABLE)])
        self.assertEqual(result["evidence_status"],"INSUFFICIENT_EVIDENCE")
        self.assertEqual(result["registered_opportunities"],2)
        self.assertEqual(result["exclusion_counts"],{"outcome_unavailable":1})
        self.assertIsNone(result["rows"][1]["economics"])
        self.assertEqual(result["matched_known_opportunities"],1)
        self.assertEqual(result["additive_diagnostics"]["scope"],"incomplete_known_subset_only")
        solo=evaluate([b],[outcome(b,status=p.UNAVAILABLE)])
        self.assertIsNone(solo["additive_diagnostics"])
        self.assertEqual(solo["rows"][0]["outcome_unavailable_reason"],"synthetic missing price receipt")
        x=outcome(b,status=p.UNAVAILABLE);x["entry_mid_usdt"]=100
        with self.assertRaises(ValueError):
            evaluate([b],[x])
        x=outcome(b,status=p.UNAVAILABLE);x["known_at"]="2027-01-01T00:00:00Z"
        with self.assertRaises(ValueError):
            evaluate([b],[x])

    def test_missing_extra_duplicate_outcome_roster_rejected(self):
        a,b=opp(0),opp(1)
        for os in ([outcome(a)], [outcome(a),outcome(a)], [outcome(a),outcome(b),outcome(opp(2))]):
            with self.subTest(os=os),self.assertRaises(ValueError):
                evaluate([a,b],list(os))

    def test_frozen_hash_tampers_and_reordering(self):
        a,b=opp(0),opp(1)
        m1,m2=freeze([a,b]),freeze([b,a])
        self.assertEqual(m1,m2)
        self.assertFalse(m1["preregistration_proven"])
        mutated=deepcopy(m1)
        mutated["rows"][0]["checks"]["funding"]=p.KILL
        with self.assertRaises(ValueError):
            p.evaluate(mutated,[outcome(a),outcome(b)],expected_manifest_sha256=m1["manifest_sha256"],synthetic_only=True)
        with self.assertRaises(ValueError):
            p.evaluate(m1,[outcome(a),outcome(b)],expected_manifest_sha256=m1["manifest_sha256"],synthetic_only=False)

    def test_duplicate_signal_and_fixed_scope(self):
        a,b=opp(0),opp(1)
        same=deepcopy(a)
        same["opportunity_id"]="alias"
        with self.assertRaises(ValueError):
            freeze([a,same])
        a["event_id"]="release"
        b["asset_id"]=a["asset_id"];b["event_id"]="release"
        with self.assertRaises(ValueError):
            freeze([a,b])
        for key,value in (("unit","USD"),("notional_usdt",999),("risk_usdt",11),
                          ("venue","BINANCE"),("strategy_id","another")):
            b=opp(1);b[key]=value
            with self.subTest(key=key),self.assertRaises(ValueError):
                freeze([a,b])

    def test_overlapping_windows_block_sum_and_ranking(self):
        a=opp(0);b=opp(1,datetime.fromisoformat(a["decision_at"])+timedelta(hours=1))
        report=evaluate([a,b],[outcome(a,101),outcome(b,102)])
        self.assertEqual(report["overlapping_opportunity_ids"],["o0","o1"])
        self.assertEqual(report["matched_known_opportunities"],2)
        self.assertEqual(report["evidence_status"],"INSUFFICIENT_EVIDENCE")
        self.assertIsNone(report["additive_diagnostics"])
        self.assertFalse(report["portfolio_backtest_available"])

    def test_touching_windows_are_nonoverlapping(self):
        a=opp(0);b=opp(1,datetime.fromisoformat(a["decision_at"])+timedelta(hours=24))
        report=evaluate([a,b],[outcome(a),outcome(b)])
        self.assertEqual(report["overlapping_opportunity_ids"],[])
        self.assertEqual(report["matched_known_opportunities"],2)

    def test_top_five_masks_common_across_identical_arms_and_costs(self):
        rows=[opp(i,failures=(("funding",p.KILL),)) for i in range(7)]
        receipts=[outcome(x,exit_mid=95+i,fees=1) for i,x in enumerate(rows)]
        d=evaluate(rows,receipts)["additive_diagnostics"]
        trims=d["stress_after_common_removals"]
        base=trims["baseline_best_5_trades"]
        inc=trims["incremental_best_5_opportunities"]
        self.assertEqual(base["removed_groups"],["o6","o5","o4","o3","o2"])
        self.assertEqual(inc["removed_groups"],["o0","o1","o2","o3","o4"])
        self.assertEqual(base["removed_opportunities"],5)
        self.assertEqual(inc["opportunities"],2)
        self.assert_money(base["baseline_base_usdt"],-92)
        self.assert_money(base["baseline_double_adverse_usdt"],-94)
        self.assert_money(base["delta_double_adverse_usdt"],94)
        self.assertEqual(len(trims["baseline_best_5_weeks"]["removed_groups"]),5)
        self.assertEqual(trims["incremental_best_5_weeks"]["opportunities"],2)
        trim_empty=evaluate(rows[:1],receipts[:1])["additive_diagnostics"]["stress_after_common_removals"]["baseline_best_5_trades"]
        self.assertEqual(trim_empty["opportunities"],0)
        self.assertIsNone(trim_empty["delta_base_usdt"])

    def test_invalid_timing_and_cutover(self):
        for key,val in (("gate_known_at","2026-01-05T00:00:01Z"),
                        ("entry_at","2026-01-05T02:00:00Z"),
                        ("decision_at","2026-01-05T00:00:00+01:00"),
                        ("exit_at","2027-01-01T00:00:00Z")):
            a=opp(0);a[key]=val
            with self.subTest(key=key),self.assertRaises(ValueError):
                freeze([a])
        r=opp(0,datetime(2026,12,30,23,tzinfo=timezone.utc))
        with self.assertRaises(ValueError):
            freeze([r])
        r=opp(0);x=outcome(r);x["known_at"]="2027-01-01T00:00:00Z"
        with self.assertRaises(ValueError):
            evaluate([r],[x])

    def test_funding_completeness_units_and_signed_order(self):
        r=opp(0)
        base=outcome(r,funding_rates=(.01,-.01))
        variants=[]
        x=deepcopy(base);x["funding_schedule_complete"]=False;variants.append(x)
        x=deepcopy(base);x["funding_settlements"].pop();variants.append(x)
        x=deepcopy(base);x["funding_settlements"].append(x["funding_settlements"][0]);variants.append(x)
        x=deepcopy(base);x["funding_settlements"][0]["rate_unit"]="PERCENT";variants.append(x)
        x=deepcopy(base);x["funding_settlements"][0]["rate_kind"]="PREDICTED";variants.append(x)
        x=deepcopy(base);x["funding_settlements"][0].pop("rate_kind");variants.append(x)
        x=deepcopy(base);x["funding_settlements"][0]["known_at"]="2026-01-05T00:00:00Z";variants.append(x)
        x=deepcopy(base);x["funding_settlements"][0]["instrument_id"]="other";variants.append(x)
        x=deepcopy(base);x["expected_settlement_at"][0]=r["exit_at"];variants.append(x)
        for x in variants:
            with self.subTest(x=x),self.assertRaises(ValueError):
                evaluate([r],[x])
        # Empty schedule must be explicit, not inferred from missing records.
        x=outcome(r);x.pop("expected_settlement_at")
        with self.assertRaises(ValueError):
            evaluate([r],[x])

    def test_cost_and_identity_invalid_no_fabricated_pnl(self):
        r=opp(0)
        for key,value in (("entry_fee_usdt",-1),("entry_fee_usdt",True),("exit_mid_usdt",float("inf")),
                          ("price_basis","unverified"),("instrument_id","other"),
                          ("side","SHORT"),("entry_mid_usdt",0),("synthetic_only",False),
                          ("asset_id","other"),("strategy_id","other"),("strategy_family","RF01"),("event_id","different"),("notional_usdt",999),("risk_usdt",11),
                          ("known_at",r["entry_at"])):
            x=outcome(r);x[key]=value
            with self.subTest(key=key),self.assertRaises(ValueError):
                evaluate([r],[x])


    def test_exact_direct_delta_with_huge_pass_and_tiny_kill(self):
        a,b=opp(0),opp(1,failures=(("funding",p.KILL),))
        result=evaluate([a,b],[outcome(a,1e40),outcome(b,100,fees=1e-40)])
        totals=result["additive_diagnostics"]
        attr=totals["filter_attribution"]
        self.assert_money(totals["delta_base_usdt"],"1e-40")
        self.assert_money(totals["delta_double_adverse_usdt"],"2e-40")
        self.assert_money(attr["joint_rejection_sets"][0]["delta_base_usdt"],"1e-40")
        self.assert_money(attr["exclusive_leave_one_out_effects"]["funding"]["exclusive_delta_base_usdt"],"1e-40")
        # No loss of a tiny fixed contribution even if an external Decimal
        # context is changed or an arm total is many orders larger.
        with localcontext() as ctx:
            ctx.prec=3
            ctx.rounding=ROUND_UP
            self.assertEqual(result,evaluate([a,b],[outcome(a,1e40),outcome(b,100,fees=1e-40)]))

    def test_recurring_fraction_exact_internal_attribution(self):
        a,b=opp(0),opp(1,failures=(("funding",p.KILL),("liquidity",p.KILL)))
        x=outcome(a,4);x["entry_mid_usdt"]=3
        y=outcome(b,4);y["entry_mid_usdt"]=3
        manifest=freeze([a,b])
        rows=[]
        for frozen,receipt,gate in zip(manifest["rows"],[x,y],[p.PASS,p.KILL]):
            rows.append({**frozen,"economics":p._receipt(frozen,receipt,Fraction(1000)),"comparable_gate":gate})
        t=p._totals(rows)
        self.assertEqual(t["delta_base_usdt"],Fraction(-1000,3))
        self.assertEqual(t["overlay_base_usdt"],t["baseline_base_usdt"]+t["delta_base_usdt"])
        self.assertEqual(p._attribution(rows)["joint_rejection_sets"][0]["delta_base_usdt"],t["delta_base_usdt"])
        displayed=evaluate([a,b],[x,y])
        with localcontext() as ctx:
            ctx.prec=80
            self.assertEqual(Decimal(displayed["additive_diagnostics"]["delta_base_usdt"]),Decimal(-1000)/Decimal(3))

    def test_event_families_require_event_id_and_bound_outcome(self):
        for family in p.EVENT_FAMILIES:
            with self.subTest(family=family):
                x=opp(0,strategy_family=family,strategy_id=family+"-fixed")
                with self.assertRaises(ValueError):
                    freeze([x])
                x["event_id"]="release-1"
                y=outcome(x)
                self.assertEqual(evaluate([x],[y])["matched_known_opportunities"],1)
                y["event_id"]="different-release"
                with self.assertRaises(ValueError):
                    evaluate([x],[y])
                z=opp(1,strategy_id=x["strategy_id"],strategy_family=family,event_id=x["event_id"])
                z["asset_id"]=x["asset_id"]
                with self.assertRaises(ValueError):
                    freeze([x,z])
        x=opp(0,strategy_id="RF01-fixed",strategy_family="OTHER")
        with self.assertRaises(ValueError):
            freeze([x])

    def test_risk_boundary_is_exact_and_never_cherry_picks(self):
        a,b=opp(0),opp(1)
        result=evaluate([a,b],[outcome(a,100,fees=5),outcome(b,100,fees=5.000000000001)])
        self.assertFalse(result["rows"][0]["stressed_loss_breaches_fixed_risk"])
        self.assertTrue(result["rows"][1]["stressed_loss_breaches_fixed_risk"])
        self.assertFalse(result["risk_budget_pass"])
        self.assertEqual(result["risk_breach_opportunity_ids"],["o1"])
        self.assertEqual(result["evidence_status"],"INSUFFICIENT_EVIDENCE")
        self.assertEqual(result["matched_known_opportunities"],2)
        self.assert_money(result["additive_diagnostics"]["overlay_double_adverse_usdt"],"-20.000000000002")
        self.assertEqual(result["rows"][1]["comparable_gate"],p.PASS)
        self.assertFalse(result["eligible_for_research"])


if __name__ == "__main__":
    unittest.main()
