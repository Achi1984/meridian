import unittest
from rf16_20 import *

D = "2024-07-20T00:00:00Z"
ORIG = dict(vintage="v1", published="2024-01-10T00:00:00Z", kind="original", unlock_at="2024-07-24T00:00:00Z",
            unlock_tokens=3.3e6, circulating_tokens=1e8, circulating_vintage="v1")
REV = dict(vintage="v2", published="2024-07-16", kind="revision", unlock_at="2024-07-24T00:00:00Z",
           unlock_tokens=2.0e6, circulating_tokens=1.1e8, circulating_vintage="v2")
VEN = dict(instrument_id="X-USDT-SWAP", asset_id="X", listed_at="2023-01-01T00:00:00Z", delisted_at=None, migrated_from=None)


class RF16(unittest.TestCase):
    def test_original_before_revision(self):
        v, _, f, b = rf16_supply("2024-07-16T12:00:00Z", [ORIG, REV], VEN)  # date-only revision not yet usable
        self.assertEqual((v, b), (PASS, "SCHEDULED")); self.assertAlmostEqual(f, .033)

    def test_revision_next_utc_day(self):
        _, _, f, _ = rf16_supply("2024-07-17T00:00:00Z", [ORIG, REV], VEN)
        self.assertAlmostEqual(f, 2.0e6 / 1.1e8)

    def test_vintage_mismatch(self):
        bad = dict(REV, circulating_vintage="v1")
        self.assertEqual(rf16_supply(D, [ORIG, bad], VEN)[1], ["supply_vintage_mismatch"])

    def test_missing_original(self):
        self.assertEqual(rf16_supply(D, [REV], VEN)[0], UNAVAILABLE)

    def test_scheduled_not_actual_after_due(self):
        self.assertEqual(rf16_supply("2024-07-25T00:00:00Z", [ORIG], VEN)[1], ["unlock_due_without_actual_receipt"])

    def test_actual_only_when_known(self):
        r = dict(ORIG, actual_unlock_tokens=1e6, actual_known_at="2024-07-26T00:00:00Z")
        self.assertEqual(rf16_supply("2024-07-25T00:00:00Z", [r], VEN)[0], UNAVAILABLE)
        v, _, f, b = rf16_supply("2024-07-27T00:00:00Z", [r], VEN)
        self.assertEqual((v, b), (PASS, "ACTUAL")); self.assertAlmostEqual(f, .01)

    def test_delisting_prelisting_migration(self):
        self.assertIn("after_delisting", rf16_supply(D, [ORIG], dict(VEN, delisted_at="2024-07-01T00:00:00Z"))[1])
        self.assertIn("before_listing", rf16_supply(D, [ORIG], dict(VEN, listed_at="2024-07-21T00:00:00Z"))[1])
        self.assertIn("contract_migration_excluded", rf16_supply(D, [ORIG], dict(VEN, migrated_from="OLD"))[1])

    def test_2027_rejected(self):
        self.assertEqual(rf16_supply("2027-01-01T00:00:00Z", [ORIG], VEN)[1], ["malformed_input"])


def S(h, rate, unit="bp"):
    return dict(settlement_at=f"2024-03-01T{h:02d}:00:00Z", rate=rate, unit=unit, known_at=f"2024-03-01T{h:02d}:00:01Z")


class RF17(unittest.TestCase):
    def test_units_and_interval(self):
        v, d, _ = rf17_daily_funding([S(0, 3), S(8, 3)], 8)
        self.assertEqual(v, PASS); self.assertAlmostEqual(d, 0.0009)  # 3bp/8h == 9bp/day
        _, d4, _ = rf17_daily_funding([S(0, 3), S(4, 3)], 4)
        self.assertAlmostEqual(d4, 0.0018)  # same 3bp but 4h interval: 2x; fixed 8h assumption is wrong

    def test_counterexample_percent_vs_fraction(self):
        _, d, _ = rf17_daily_funding([S(0, .01, "percent"), S(8, .01, "percent")], 8)
        self.assertAlmostEqual(d, 0.0003)  # 1bp/8h; reading it as fraction would give 3%/day

    def test_gap_mixed_unit_future_known(self):
        self.assertEqual(rf17_daily_funding([S(0, 3), S(16, 3)], 8)[0], UNAVAILABLE)
        self.assertEqual(rf17_daily_funding([S(0, 3), S(8, 3, "percent")], 8)[2], ["unit_missing_or_mixed"])
        bad = S(8, 3); bad["known_at"] = "2024-03-01T07:00:00Z"
        self.assertEqual(rf17_daily_funding([S(0, 3), bad], 8)[0], UNAVAILABLE)

    def test_oi(self):
        a = dict(unit="contracts", value=100., market_at="2024-03-01T00:00:00Z", ingested_at="2024-03-01T00:05:00Z", contract_value=.01)
        b = dict(a, value=120., market_at="2024-03-02T00:00:00Z", ingested_at="2024-03-02T00:05:00Z")
        v, ch, _ = rf17_oi_change(b, a); self.assertEqual(v, PASS); self.assertAlmostEqual(ch, .2)
        self.assertEqual(rf17_oi_change(dict(b, unit="base"), a)[2], ["unit_mismatch"])
        self.assertEqual(rf17_oi_change(dict(b, contract_value=1), a)[2], ["contract_multiplier_changed"])
        # ingestion time is not market time: 24h apart by ingestion only
        late = dict(b, market_at="2024-03-01T20:00:00Z", ingested_at="2024-03-02T00:05:00Z")
        self.assertEqual(rf17_oi_change(late, a)[2], ["not_24h_by_market_time"])


def opp(i, g, asset="A", week=0, known=True):
    day = 1 + 7 * week
    return dict(signal_id=i, asset=asset, decision_at=f"2024-01-{day:02d}T00:00:00Z", gross_return=g if known else None,
                outcome_known_at=f"2024-01-{day+1:02d}T00:00:00Z" if known else None)


def V(v, i=None, at="2023-12-31T00:00:00Z"):
    return dict(verdict=v, verdict_at=at)


class RF18(unittest.TestCase):
    def test_identical_screen_zero_delta(self):
        o = [opp("a", .01), opp("b", -.02)]
        r = rf18_paired(o, {"a": V(PASS), "b": V(PASS)})
        self.assertEqual(r["paired_delta_known"], 0); self.assertIsNone(r["profitability_claim"])

    def test_rejected_loser_helps_rejected_winner_hurts(self):
        o = [opp("a", .01), opp("b", -.02)]
        r = rf18_paired(o, {"a": V(PASS), "b": V(KILL)})
        self.assertAlmostEqual(r["paired_delta_known"], .022)  # -(-.02-.002)
        r = rf18_paired(o, {"a": V(KILL), "b": V(PASS)})
        self.assertAlmostEqual(r["paired_delta_known"], -.008)

    def test_unknown_accounting_and_bounds(self):
        o = [opp("a", .01), opp("b", -.02), opp("c", .03), opp("d", 0, known=False)]
        r = rf18_paired(o, {"a": V(PASS), "b": V(KILL), "d": V(PASS)})  # c has no verdict
        self.assertEqual(r["counts"]["verdict_unknown"], 1); self.assertEqual(r["counts"]["outcome_unknown"], 1)
        lo, hi = r["delta_bounds_with_unknown"]
        self.assertAlmostEqual(lo, .022 - .028); self.assertAlmostEqual(hi, .022)
        self.assertEqual(r["status"], "INSUFFICIENT_EVIDENCE")

    def test_hindsight_verdict_excluded(self):
        o = [opp("a", -.05)]
        r = rf18_paired(o, {"a": V(KILL, at="2024-01-02T00:00:00Z")})  # after decision
        self.assertEqual(r["counts"]["hindsight"], 1); self.assertEqual(r["paired_delta_known"], 0)

    def test_cost_frozen_and_doubled_same_both_arms(self):
        o = [opp("a", .01), opp("b", .001)]
        base = rf18_paired(o, {"a": V(PASS), "b": V(KILL)})["paired_delta_known"]
        dbl = rf18_paired(o, {"a": V(PASS), "b": V(KILL)}, cost_multiplier=2)["paired_delta_known"]
        self.assertAlmostEqual(base, .001); self.assertAlmostEqual(dbl, .003)  # cheap trade rejected; screen gain depends on cost
        with self.assertRaises(ValueError): rf18_paired(o, {}, cost_multiplier=3)

    def test_ids(self):
        with self.assertRaises(ValueError): rf18_paired([opp("a", 0), opp("a", 0)], {})
        with self.assertRaises(ValueError): rf18_paired([opp("a", 0)], {"z": V(PASS)})

    def test_sufficiency_threshold(self):
        o = [opp(f"s{i}", .01, asset=f"A{i}") for i in range(30)]
        r = rf18_paired(o, {k["signal_id"]: V(PASS) for k in o})
        self.assertEqual((r["clusters"], r["status"]), (30, "EVALUABLE"))
        self.assertIsNone(r["profitability_claim"])


if __name__ == "__main__":
    unittest.main()
