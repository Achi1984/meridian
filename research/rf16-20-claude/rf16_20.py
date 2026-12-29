"""RF16-RF18 independent stdlib reference. Synthetic, offline, no data access, no execution.

Verdicts are PASS / KILL / UNAVAILABLE. Missing or inconsistent evidence is UNAVAILABLE, never PASS.
No function here estimates profitability.
"""
from datetime import date, datetime, timedelta, timezone
from math import isfinite

PASS, KILL, UNAVAILABLE = "PASS", "KILL", "UNAVAILABLE"
START = datetime(2021, 1, 1, tzinfo=timezone.utc)
LOCK = datetime(2027, 1, 1, tzinfo=timezone.utc)  # no 2027 records


def num(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool) and isfinite(x)


def ts(v):
    """Strict UTC timestamp inside the pre-2027 window. Date-only strings are rejected here."""
    if not isinstance(v, str) or len(v) < 11:
        raise ValueError("UTC timestamp required")
    t = datetime.fromisoformat(v.replace("Z", "+00:00"))
    if t.tzinfo is None or t.utcoffset() != timedelta(0):
        raise ValueError("UTC timestamp required")
    if not START <= t < LOCK:
        raise ValueError("outside 2021-2026")
    return t


def available_from(rec):
    """Earliest moment a record may be used. Date-only publication -> next UTC midnight (conservative)."""
    v = rec.get("published")
    if isinstance(v, str) and len(v) == 10:
        d = date.fromisoformat(v)
        t = datetime(d.year, d.month, d.day, tzinfo=timezone.utc) + timedelta(days=1)
        if not START <= t < LOCK:
            raise ValueError("outside 2021-2026")
        return t
    return ts(v)


# ---------------------------------------------------------------- RF16
def rf16_supply(decision, revisions, venue):
    """Point-in-time unlock/supply/venue audit.

    revisions: list of dicts {vintage, published, kind: original|revision, unlock_at, unlock_tokens,
               circulating_tokens, circulating_vintage, actual_unlock_tokens?, actual_known_at?}
    venue: {instrument_id, asset_id, listed_at, delisted_at|None, migrated_from|None}
    Returns (verdict, reasons, fraction_or_None, basis) with basis SCHEDULED or ACTUAL.
    """
    reasons = []
    try:
        d = ts(decision)
        if not isinstance(revisions, list) or not revisions:
            return UNAVAILABLE, ["no_revision_chain"], None, None
        known = []
        for r in revisions:
            known.append((available_from(r), r))
        known.sort(key=lambda p: p[0])
        if sum(1 for _, r in known if r.get("kind") == "original") != 1:
            reasons.append("original_missing_or_duplicated")
        elif known[0][1].get("kind") != "original":
            reasons.append("original_not_earliest")
        if len({a for a, _ in known}) != len(known):
            reasons.append("ambiguous_same_time_revisions")
        visible = [(a, r) for a, r in known if a <= d]
        if not visible:
            reasons.append("nothing_known_at_decision")
        # venue identity incl. delistings
        listed = ts(venue["listed_at"])
        delisted = ts(venue["delisted_at"]) if venue.get("delisted_at") else None
        if not isinstance(venue.get("instrument_id"), str) or not venue["instrument_id"]:
            reasons.append("venue_identity_missing")
        if venue.get("migrated_from"):
            reasons.append("contract_migration_excluded")
        if d < listed:
            reasons.append("before_listing")
        if delisted is not None and d >= delisted:
            reasons.append("after_delisting")
        if reasons:
            return UNAVAILABLE, reasons, None, None
        _, cur = visible[-1]  # latest known revision only; no backfill from later ones
        unlock_at = ts(cur["unlock_at"])
        # denominator must be the vintage of the same revision
        if cur.get("circulating_vintage") != cur.get("vintage"):
            return UNAVAILABLE, ["supply_vintage_mismatch"], None, None
        circ, tokens = cur.get("circulating_tokens"), cur.get("unlock_tokens")
        if not (num(circ) and num(tokens) and circ > 0 and tokens >= 0):
            return UNAVAILABLE, ["bad_supply_numbers"], None, None
        basis, used = "SCHEDULED", tokens
        if "actual_unlock_tokens" in cur:
            ak = cur.get("actual_known_at")
            if not num(cur["actual_unlock_tokens"]) or cur["actual_unlock_tokens"] < 0 or not isinstance(ak, str):
                return UNAVAILABLE, ["bad_actual_receipt"], None, None
            if ts(ak) <= d and ts(ak) >= unlock_at:
                basis, used = "ACTUAL", cur["actual_unlock_tokens"]
        if unlock_at <= d and basis == "SCHEDULED":
            return UNAVAILABLE, ["unlock_due_without_actual_receipt"], None, None
        return PASS, [], used / circ, basis
    except (KeyError, ValueError, TypeError):
        return UNAVAILABLE, ["malformed_input"], None, None


# ---------------------------------------------------------------- RF17
UNIT_TO_FRACTION = {"fraction": 1.0, "percent": 0.01, "bp": 0.0001}


def rf17_daily_funding(settlements, declared_interval_h):
    """Daily-equivalent funding from the latest *settled* rate; units and interval verified.

    settlements: >=2 dicts {settlement_at, rate, unit, known_at}. Interval is *observed* from
    timestamps and must equal the declared interval; mixed units are rejected.
    Returns (verdict, daily_fraction|None, reasons).
    """
    try:
        if not num(declared_interval_h) or declared_interval_h <= 0 or len(settlements) < 2:
            return UNAVAILABLE, None, ["schedule_unverifiable"]
        rows = sorted(settlements, key=lambda s: ts(s["settlement_at"]))
        times = [ts(s["settlement_at"]) for s in rows]
        if len(set(times)) != len(times):
            return UNAVAILABLE, None, ["duplicate_settlement"]
        gaps = {(b - a) for a, b in zip(times, times[1:])}
        if gaps != {timedelta(hours=declared_interval_h)}:
            return UNAVAILABLE, None, ["interval_mismatch_or_gap"]
        if len({s["unit"] for s in rows}) != 1 or rows[0]["unit"] not in UNIT_TO_FRACTION:
            return UNAVAILABLE, None, ["unit_missing_or_mixed"]
        last = rows[-1]
        if not num(last["rate"]) or ts(last["known_at"]) < ts(last["settlement_at"]):
            return UNAVAILABLE, None, ["rate_invalid_or_known_before_settlement"]
        daily = last["rate"] * UNIT_TO_FRACTION[last["unit"]] * 24 / declared_interval_h
        return PASS, daily, []
    except (KeyError, ValueError, TypeError):
        return UNAVAILABLE, None, ["malformed_input"]


def rf17_oi_change(now, prior, price_now=None, price_prior=None):
    """24h OI change in one unit. Rows {unit, value, market_at, ingested_at, contract_value?}.

    market_at (exchange time) must be exactly 24h apart; ingested_at is not a substitute.
    Units contracts/base/quote_usd are not interchangeable unless converted with explicit factors.
    """
    try:
        a, b = ts(prior["market_at"]), ts(now["market_at"])
        if b - a != timedelta(hours=24):
            return UNAVAILABLE, None, ["not_24h_by_market_time"]
        if ts(now["ingested_at"]) < b or ts(prior["ingested_at"]) < a:
            return UNAVAILABLE, None, ["ingested_before_market_time"]
        if prior["unit"] != now["unit"] or prior["unit"] not in ("contracts", "base", "quote_usd"):
            return UNAVAILABLE, None, ["unit_mismatch"]
        if prior["unit"] == "contracts" and prior.get("contract_value") != now.get("contract_value"):
            return UNAVAILABLE, None, ["contract_multiplier_changed"]
        if not (num(prior["value"]) and num(now["value"]) and prior["value"] > 0 and now["value"] >= 0):
            return UNAVAILABLE, None, ["bad_values"]
        return PASS, now["value"] / prior["value"] - 1, []
    except (KeyError, ValueError, TypeError):
        return UNAVAILABLE, None, ["malformed_input"]


# ---------------------------------------------------------------- RF18
FROZEN_COST_ROUND_TRIP = 0.0020  # fixed a priori, identical for both arms; never tuned
MIN_CLUSTERS = 30  # from the frozen RF protocol


def rf18_paired(opportunities, verdicts, cost=FROZEN_COST_ROUND_TRIP, cost_multiplier=1):
    """Paired comparison: frozen baseline takes every signal; screen takes only RF15 PASS.

    opportunities: list of {signal_id, asset, decision_at, gross_return|None, outcome_known_at|None}
    verdicts: {signal_id: {verdict, verdict_at}} from RF15 (frozen before outcomes).
    Both arms use identical signal IDs and identical cost. Rejected (KILL) and unknown (UNAVAILABLE
    verdict or missing outcome) are counted separately; unknowns are bounded, not guessed.
    """
    if not num(cost) or cost < 0 or cost_multiplier not in (1, 2):
        raise ValueError("cost must be a frozen nonnegative constant, multiplier 1 or 2")
    ids = [o["signal_id"] for o in opportunities]
    if len(set(ids)) != len(ids):
        raise ValueError("duplicate signal_id")
    if set(verdicts) - set(ids):
        raise ValueError("verdict for unknown signal_id")
    c = cost * cost_multiplier
    acc = {"accepted": [], "rejected": [], "verdict_unknown": [], "outcome_unknown": [], "hindsight": []}
    for o in opportunities:
        sid, v = o["signal_id"], verdicts.get(o["signal_id"])
        ok_out = num(o.get("gross_return")) and o.get("outcome_known_at")
        if v is None or v.get("verdict") not in (PASS, KILL, "WARN"):
            acc["verdict_unknown"].append(sid)
            continue
        try:
            late = not ts(v["verdict_at"]) <= ts(o["decision_at"])
            if ok_out:
                late = late or not ts(o["decision_at"]) < ts(o["outcome_known_at"])
        except (KeyError, ValueError, TypeError):
            late = True  # verdict not provably frozen before the decision
        if late:
            acc["hindsight"].append(sid)  # verdict not provably frozen before decision/outcome
            continue
        if not ok_out:
            acc["outcome_unknown"].append(sid)
            continue
        acc["accepted" if v["verdict"] == PASS else "rejected"].append(sid)
    net = {o["signal_id"]: o["gross_return"] - c for o in opportunities if num(o.get("gross_return"))}
    s = lambda k: sum(net[i] for i in acc[k] if i in net)
    # Known paired delta = screen minus baseline over fully known pairs = -(net of rejected).
    known_delta = -s("rejected")
    unknown_n = sum(len(acc[k]) for k in ("verdict_unknown", "outcome_unknown", "hindsight"))
    # Bounds for unknown signals with a known outcome: screen could have rejected (delta -net) or accepted (0).
    unk_net = [net[i] for k in ("verdict_unknown", "hindsight") for i in acc[k] if i in net]
    lo = known_delta + sum(-x for x in unk_net if -x < 0)
    hi = known_delta + sum(-x for x in unk_net if -x > 0)
    clusters = {(o["asset"], ts(o["decision_at"]).isocalendar()[:2]) for o in opportunities if o["signal_id"] in acc["accepted"] + acc["rejected"]}
    return {
        "n_baseline": len(ids), "counts": {k: len(v) for k, v in acc.items()}, "unknown_total": unknown_n,
        "paired_delta_known": known_delta, "delta_bounds_with_unknown": (lo, hi),
        "clusters": len(clusters),
        "status": "INSUFFICIENT_EVIDENCE" if len(clusters) < MIN_CLUSTERS or unknown_n else "EVALUABLE",
        "profitability_claim": None,
    }
