"""Synthetic source receipt fixtures only; all dates strictly before 2027."""
from dataclasses import replace
import json
import unittest

from receipts import Candidate, KILL, PASS, UNAVAILABLE, audit, create_receipt

D = "2026-06-01T12:00:00Z"
OBS = "2026-06-01T11:30:00Z"
KNOWN = "2026-06-01T11:31:00Z"
WSTART = "2026-05-31T11:30:00Z"
ANNOUNCE = "2026-05-15T10:00:00Z"
RELEASE = "2026-06-03T10:00:00Z"
C = Candidate("synthetic:asset", "evt1", "OKX", "SYN-USDT-SWAP")
ASSET = {"asset_id": C.asset_id, "token_unit": "SYN"}
EVENT = {**ASSET, "event_id": C.event_id}
INSTR = {**ASSET, "venue": C.venue, "instrument": C.instrument}
WINDOW = {"window_start": WSTART, "window_end": OBS}


def row(kind, payload, event_at=OBS, published_at=KNOWN, known_at=KNOWN, locator=None):
    if locator is None:
        locator = kind + ":synthetic"
    return create_receipt(
        kind=kind, event_at=event_at, published_at=published_at, known_at=known_at,
        source_uri="https://example.invalid/" + kind, source_sha256="a"*64,
        locator=locator, payload=payload,
    )


def event(amount=6, revision=1, supersedes=None, at=ANNOUNCE, status="SCHEDULED", **kwargs):
    return row("EVENT", {**EVENT, "revision": revision, "supersedes": supersedes,
                         "status": status, "unlock_tokens": amount,
                         "release_at": RELEASE, **kwargs},
               event_at=at, published_at=at, known_at=at, locator=f"event:rev{revision}")


def coverage(head, revision=1, **kwargs):
    return row("EVENT_COVERAGE", {**EVENT, "complete": True, "complete_through": D,
                                 "latest_revision": revision,
                                 "head_receipt_sha256": head.receipt_sha256, **kwargs},
               event_at=D, published_at=D, known_at=D)


def sample(amount=6):
    e = event(amount)
    return [
        e, coverage(e),
        row("SUPPLY", {**ASSET, "circulating_tokens": 100, "market_cap": 50, "fdv": 500}),
        row("IDENTITY", {**INSTR, "status": "TRADING", "instrument_type": "LINEAR_PERP",
                         "quote": "USDT", "listed_at": "2020-12-01T00:00:00Z",
                         "delisting_at": "2026-10-01T00:00:00Z"}),
        row("MARKET", {**INSTR, **WINDOW, "mark_price": 1, "quote": "USDT",
                       "coin_24h": -.05, "btc_24h": .01, "eth_24h": .02, "peers_24h": .01,
                       "peer_assets": ["synthetic:peer"], "historically_eligible_peers": True}),
        row("FUNDING", {**INSTR, "rate": .001, "actual_settlement": True,
                        "latest_confirmed": True, "settlement_at": "2026-06-01T08:00:00Z"}),
        row("OI", {**INSTR, **WINDOW, "start_oi": 100, "end_oi": 120, "oi_unit": "SYN"}),
    ]


def edit(rows, kind, props=None, **meta):
    """Replace fixture with a freshly bound, modified receipt."""
    result = []
    for r in rows:
        if r.kind != kind:
            result.append(r)
            continue
        p = json.loads(r.payload_json)
        p.update(props or {})
        args = dict(event_at=r.event_at, published_at=r.published_at, known_at=r.known_at,
                    locator=r.locator)
        args.update(meta)
        result.append(row(kind, p, **args))
    return result


class ReceiptTests(unittest.TestCase):
    def one(self, rows, decision_at=D):
        report = audit([C], rows, decision_at)
        self.assertFalse(report["execution_authorized"])
        self.assertFalse(report["rows"][0]["execution_authorized"])
        return report["rows"][0]

    def all_(self, rows, expected):
        self.assertEqual(self.one(rows)["verdicts"], dict.fromkeys(("RF01", "RF02", "RF05"), expected))

    def test_baseline_and_counts(self):
        rows = sample()
        report = audit([C], rows, D)
        self.assertEqual(report["coverage"]["complete_candidates"], 1)
        self.assertEqual(report["coverage"]["unique_valid_receipts"], 7)
        self.assertEqual(report["coverage"]["verdict_counts"]["RF01"][PASS], 1)
        result = self.one(rows)
        self.assertEqual(result["verdicts"], dict.fromkeys(("RF01", "RF02", "RF05"), PASS))
        self.assertEqual(len(result["receipt_sha256"]), 7)
        self.assertEqual(result["metrics"]["unlock_fraction"], .06)

    def test_fixed_unlock_threshold(self):
        self.all_(sample(4), KILL)
        self.all_(sample(5), PASS)

    def test_rf05_does_not_depend_on_funding_or_oi(self):
        rows = [r for r in sample() if r.kind not in ("FUNDING", "OI")]
        self.assertEqual(self.one(rows)["verdicts"], {"RF01": PASS, "RF02": UNAVAILABLE, "RF05": PASS})

    def test_rf02_and_rf05_fixed_thresholds(self):
        rows = edit(sample(), "FUNDING", {"rate": 0})
        self.assertEqual(self.one(rows)["verdicts"]["RF02"], KILL)
        self.assertEqual(self.one(rows)["verdicts"]["RF05"], PASS)
        rows = edit(sample(), "OI", {"end_oi": 100})
        self.assertEqual(self.one(rows)["verdicts"]["RF02"], KILL)
        self.assertEqual(self.one(edit(sample(), "SUPPLY", {"market_cap": 100}))["verdicts"]["RF05"], PASS)
        self.assertEqual(self.one(edit(sample(), "SUPPLY", {"market_cap": 101}))["verdicts"]["RF05"], KILL)
        rows = edit(sample(), "MARKET", {"coin_24h": -.015, "peers_24h": 0})
        self.assertEqual(self.one(rows)["verdicts"], {"RF01": PASS, "RF02": KILL, "RF05": KILL})
        # Same relative weakness but negative peers cannot satisfy RF02.
        rows = edit(sample(), "MARKET", {"peers_24h": -.01})
        self.assertEqual(self.one(rows)["verdicts"], {"RF01": PASS, "RF02": KILL, "RF05": PASS})

    def test_decimal_relative_weakness_boundary(self):
        rows = edit(sample(), "MARKET", {"coin_24h": .01, "btc_24h": .03,
                                         "eth_24h": .03, "peers_24h": .03})
        self.assertEqual(self.one(rows)["metrics"]["weakness"], -.02)
        self.all_(rows, PASS)
        rows = edit(rows, "MARKET", {"coin_24h": .010000000000000002})
        self.assertEqual(self.one(rows)["verdicts"], {"RF01": PASS, "RF02": KILL, "RF05": KILL})

    def test_current_revision_replaces_amount(self):
        rows = sample()
        e2 = event(2, 2, rows[0].receipt_sha256, at="2026-05-30T12:00:00Z")
        rows[1] = coverage(e2, 2)
        rows.append(e2)
        self.all_(rows, KILL)
        self.assertEqual(self.one(rows)["metrics"]["revision"], 2)

    def test_cancellation(self):
        rows = sample()
        e2 = event(0, 2, rows[0].receipt_sha256, at="2026-05-30T12:00:00Z",
                   status="CANCELLED", release_at=None)
        rows[1] = coverage(e2, 2)
        rows.append(e2)
        self.all_(rows, KILL)

    def test_outside_release_window(self):
        for release in ("2026-06-01T11:00:00Z", "2026-06-08T12:00:01Z"):
            rows = sample()
            rows[0] = event(release_at=release)
            rows[1] = coverage(rows[0])
            self.all_(rows, KILL)

    def test_later_known_revision_is_not_backfilled(self):
        rows = sample()
        e2 = event(2, 2, rows[0].receipt_sha256, at="2026-06-01T12:30:00Z")
        rows.append(e2)
        self.all_(rows, PASS)
        self.assertEqual(audit([C], rows, D)["coverage"]["postdecision_receipts_excluded"], 1)

    def test_gap_and_wrong_supersedes(self):
        rows = sample()
        e3 = event(6, 3, rows[0].receipt_sha256, at="2026-05-30T12:00:00Z")
        rows[1] = coverage(e3, 3)
        rows.append(e3)
        self.assertIn("EVENT_REVISION_GAP", self.one(rows)["reasons"])
        rows = sample()
        e2 = event(6, 2, "f"*64, at="2026-05-30T12:00:00Z")
        rows[1] = coverage(e2, 2)
        rows.append(e2)
        self.assertIn("EVENT_REVISION_CHAIN", self.one(rows)["reasons"])

    def test_missing_or_mismatched_event_coverage(self):
        rows = sample()
        result = self.one([r for r in rows if r.kind != "EVENT_COVERAGE"])
        self.assertIn("EVENT_COVERAGE_MISSING", result["reasons"])
        for bad in ({"complete": False}, {"head_receipt_sha256": "f"*64},
                    {"latest_revision": 2}):
            self.all_(edit(rows, "EVENT_COVERAGE", bad), UNAVAILABLE)

    def test_competing_announcement_and_competing_market(self):
        rows = sample()
        rows.append(event(2))
        self.assertIn("EVENT_REVISION_AMBIGUOUS", self.one(rows)["reasons"])
        rows = sample()
        rows += [r for r in edit(rows, "MARKET", {"coin_24h": -.06}) if r.kind == "MARKET"]
        self.assertIn("MARKET_AMBIGUOUS", self.one(rows)["reasons"])

    def test_duplicate_receipt_vs_duplicate_candidate(self):
        rows = sample()
        rows.append(rows[0])
        report = audit([C], rows, D)
        self.assertEqual(report["coverage"]["duplicate_receipts"], 1)
        self.assertEqual(report["rows"][0]["verdicts"]["RF01"], PASS)
        report = audit([C, C], rows, D)
        self.assertEqual(report["coverage"]["duplicate_candidates"], 1)
        self.assertIn("DUPLICATE_CANDIDATE", report["rows"][0]["reasons"])

    def test_malformed_digest_quarantines_even_unmatched_receipt(self):
        rows = sample()
        rows.append(replace(rows[0], payload_json='{}'))
        report = audit([C], rows, D)
        self.assertEqual(report["coverage"]["invalid_receipts"], 1)
        self.assertIn("INVALID_RECEIPT_BATCH", report["rows"][0]["reasons"])

    def test_2027_cutoff(self):
        with self.assertRaises(ValueError):
            audit([C], [], "2027-01-01T00:00:00Z")
        self.all_(edit(sample(), "IDENTITY", {"delisting_at": "2027-01-01T00:00:00Z"}), UNAVAILABLE)
        self.all_(edit(sample(), "MARKET", {},
                       known_at="2027-01-01T00:00:00Z"), UNAVAILABLE)

    def test_temporal_order_and_time_zone(self):
        self.all_(edit(sample(), "MARKET", {}, known_at="2026-06-01T11:15:00Z"), UNAVAILABLE)
        with self.assertRaises(ValueError):
            audit([C], [], "2026-06-01T12:00:00")

    def test_historical_tradability_not_later_delisting_bias(self):
        # The baseline contains a later delisting; it passes on historical evidence.
        self.all_(sample(), PASS)
        for props in ({"listed_at": "2026-06-02T00:00:00Z"},
                      {"delisting_at": "2026-05-31T00:00:00Z"},
                      {"status": "UNKNOWN"}, {"listed_at": None}):
            self.assertIn("HISTORICAL_TRADABILITY_UNPROVEN",
                          self.one(edit(sample(), "IDENTITY", props))["reasons"])
        self.all_([r for r in sample() if r.kind != "IDENTITY"], UNAVAILABLE)

    def test_join_token_unit_and_venue(self):
        self.assertIn("TOKEN_UNIT_MISMATCH", self.one(edit(sample(), "SUPPLY", {"token_unit": "X"}))["reasons"])
        self.assertIn("IDENTITY_MISSING", self.one(edit(sample(), "IDENTITY", {"venue": "BINANCE"}))["reasons"])
        self.assertIn("MARKET_FACTOR_UNIT_MISMATCH", self.one(edit(sample(), "FUNDING", {"token_unit": "X"}))["reasons"])

    def test_stale_data(self):
        for kind, at in (("MARKET", "2026-06-01T10:59:59Z"), ("SUPPLY", "2026-05-31T11:59:59Z")):
            self.assertIn(kind+"_STALE", self.one(edit(sample(), kind, {},
                                                        event_at=at))["reasons"])

    def test_peer_invalid_and_missing(self):
        for props in ({"peer_assets": [C.asset_id]}, {"peer_assets": ["x", "x"]},
                      {"historically_eligible_peers": False}, {"coin_24h": -1.1},
                      {"window_start": "2026-05-31T12:00:00Z"}):
            self.assertEqual(self.one(edit(sample(), "MARKET", props))["verdicts"],
                             {"RF01": PASS, "RF02": UNAVAILABLE, "RF05": UNAVAILABLE})

    def test_later_known_factors_are_not_backfilled(self):
        for kind in ("FUNDING", "OI"):
            rows = edit(sample(), kind, {}, known_at="2026-06-01T12:00:01Z")
            self.assertEqual(self.one(rows)["verdicts"], {"RF01": PASS, "RF02": UNAVAILABLE, "RF05": PASS})

    def test_invalid_funding_and_oi(self):
        for props in ({"actual_settlement": False}, {"latest_confirmed": False},
                      {"settlement_at": "2026-06-01T11:31:00Z"}, {"rate": True}):
            self.assertEqual(self.one(edit(sample(), "FUNDING", props))["verdicts"]["RF02"], UNAVAILABLE)
        for props in ({"start_oi": 0}, {"end_oi": -1}, {"oi_unit": ""}):
            self.assertEqual(self.one(edit(sample(), "OI", props))["verdicts"]["RF02"], UNAVAILABLE)

    def test_invalid_supply(self):
        self.all_(edit(sample(), "SUPPLY", {"circulating_tokens": True}), UNAVAILABLE)
        result = self.one(edit(sample(), "SUPPLY", {"market_cap": 1000}))
        self.assertEqual(result["verdicts"], {"RF01": PASS, "RF02": PASS, "RF05": UNAVAILABLE})


if __name__ == "__main__":
    unittest.main()
