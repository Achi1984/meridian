"""RF01/02/05 point-in-time receipt audit (offline; no network, trades or PnL).

Receipt hashes bind the supplied metadata and immutable payload. They do NOT
independently authenticate the original source bytes, completeness assertions,
point-in-time archive, or instrument mapping. A separate verified source audit
is required before these synthetic/reference primitives may support evidence.
No source, event, or decision dated 2027 or later is admitted.
The audit is per decision; a separate persistent first-eligible-event ledger is
required to deduplicate the same event across decisions. Equal-weight peer
return calculation, historical peer eligibility, OI endpoint unit consistency,
actual funding settlement schedule/completeness and source-byte authenticity
must be independently established; supplied field assertions are not proof.
"""
from collections import Counter
from dataclasses import asdict, dataclass, replace
from datetime import datetime, timedelta, timezone
from decimal import Decimal, InvalidOperation
from hashlib import sha256
from math import isfinite
import json
import re
from urllib.parse import urlsplit

START = datetime(2021, 1, 1, tzinfo=timezone.utc)
LOCK = datetime(2027, 1, 1, tzinfo=timezone.utc)
PASS, KILL, UNAVAILABLE = "PASS", "KILL", "UNAVAILABLE"
KINDS = {"EVENT", "EVENT_COVERAGE", "SUPPLY", "IDENTITY", "MARKET", "FUNDING", "OI"}
STRATEGIES = ("RF01", "RF02", "RF05")
VENUES = {"OKX", "BINANCE"}
SHA = re.compile(r"[0-9a-f]{64}")


def utc(value, *, contextual=False):
    if not isinstance(value, str):
        raise ValueError("UTC timestamp required")
    t = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if t.tzinfo is None or t.utcoffset() != timedelta(0) or t >= LOCK:
        raise ValueError("2027 locked or not UTC")
    if t < START and not contextual:
        raise ValueError("outside 2021–2026 research interval")
    return t


def finite(value):
    try:
        return isinstance(value, (int, float)) and not isinstance(value, bool) and isfinite(value)
    except (OverflowError, TypeError):
        return False


def decimal_number(value):
    # JSON's canonical numeric spelling is the evidence, not a binary-float
    # subtraction at the edge of a fixed policy threshold.
    return Decimal(str(value))


def good_text(value):
    return isinstance(value, str) and bool(value.strip()) and value == value.strip()


def hash_valid(value):
    return isinstance(value, str) and SHA.fullmatch(value) is not None


def canonical(obj):
    return json.dumps(obj, sort_keys=True, ensure_ascii=True, separators=(",", ":"), allow_nan=False)


def digest(value):
    return sha256(value.encode("utf-8")).hexdigest()


@dataclass(frozen=True)
class Receipt:
    kind: str
    event_at: str
    published_at: str
    known_at: str
    source_uri: str
    source_sha256: str
    locator: str
    payload_json: str
    receipt_sha256: str


@dataclass(frozen=True)
class Candidate:
    asset_id: str
    event_id: str
    venue: str
    instrument: str


def receipt_digest(receipt):
    values = asdict(receipt)
    del values["receipt_sha256"]
    return digest(canonical(values))


def create_receipt(*, kind, event_at, published_at, known_at, source_uri,
                   source_sha256, locator, payload):
    """Build binding metadata; a digest is not a trusted source attestation."""
    row = Receipt(kind, event_at, published_at, known_at, source_uri,
                  source_sha256, locator, canonical(payload), "")
    return replace(row, receipt_sha256=receipt_digest(row))


def inspect(row):
    """Validate metadata + canonical payload; no unverified source fetch."""
    if not isinstance(row, Receipt) or row.kind not in KINDS:
        raise ValueError("unsupported receipt kind")
    e, p, k = map(utc, (row.event_at, row.published_at, row.known_at))
    if not e <= p <= k:
        raise ValueError("event/published/known order")
    if not (hash_valid(row.source_sha256) and hash_valid(row.receipt_sha256)
            and good_text(row.locator) and good_text(row.source_uri)):
        raise ValueError("missing source binding")
    uri = urlsplit(row.source_uri)
    if uri.scheme != "https" or not uri.hostname or uri.username or uri.password:
        raise ValueError("invalid source locator")
    obj = json.loads(row.payload_json)
    if not isinstance(obj, dict) or canonical(obj) != row.payload_json:
        raise ValueError("payload not canonical object")
    if receipt_digest(row) != row.receipt_sha256:
        raise ValueError("receipt digest mismatch")
    # Reject future-year fields even in out-of-sample, superseding, or later-known
    # receipts; pre-2021 listing/announcement context may be metadata, not a row.
    for field in ("listed_at", "delisting_at", "release_at", "complete_through",
                  "window_start", "window_end", "settlement_at"):
        if field in obj and obj[field] is not None:
            utc(obj[field], contextual=field == "listed_at")
    return obj


def _match(row, payload, c):
    if payload.get("asset_id") != c.asset_id:
        return False
    if row.kind in ("EVENT", "EVENT_COVERAGE"):
        return payload.get("event_id") == c.event_id
    if row.kind == "SUPPLY":
        return True
    return (payload.get("venue"), payload.get("instrument")) == (c.venue, c.instrument)


def _latest(rows, decision, hours, label):
    selected = [(r, p) for r, p in rows if utc(r.known_at) <= decision]
    if not selected:
        return None, f"{label}_MISSING"
    latest_e = max(utc(r.event_at) for r, _ in selected)
    newest = [(r, p) for r, p in selected if utc(r.event_at) == latest_e]
    if len(newest) != 1:
        return None, f"{label}_AMBIGUOUS"
    if decision-latest_e > timedelta(hours=hours):
        return None, f"{label}_STALE"
    return newest[0], None


def _valid_event(p):
    stat = p.get("status")
    if not good_text(p.get("token_unit")):
        return False
    rev = p.get("revision")
    if type(rev) is not int or rev < 1:
        return False
    if rev == 1 and p.get("supersedes") is not None:
        return False
    if rev > 1 and not hash_valid(p.get("supersedes")):
        return False
    amount = p.get("unlock_tokens")
    if stat == "CANCELLED":
        return finite(amount) and amount == 0
    return (stat == "SCHEDULED" and finite(amount) and amount > 0
            and isinstance(p.get("release_at"), str))


def _event_chain(rows, coverage_rows, decision):
    present = [(r, p) for r, p in rows if utc(r.known_at) <= decision]
    if not present:
        return None, [], ["EVENT_MISSING"]
    if any(not _valid_event(p) for _, p in present):
        return None, [], ["EVENT_INVALID"]
    by_revision = {}
    for r, p in present:
        if p["revision"] in by_revision:
            return None, [], ["EVENT_REVISION_AMBIGUOUS"]
        by_revision[p["revision"]] = (r, p)
    revisions = len(by_revision)
    if set(by_revision) != set(range(1, revisions+1)):
        return None, [], ["EVENT_REVISION_GAP"]
    chain = [by_revision[i] for i in range(1, revisions+1)]
    for (r0, p0), (r1, p1) in zip(chain, chain[1:]):
        if (p1["supersedes"] != r0.receipt_sha256
                or p0.get("token_unit") != p1.get("token_unit")
                or not utc(r0.event_at) <= utc(r1.event_at)
                or not utc(r0.published_at) <= utc(r1.published_at)
                or not utc(r0.known_at) <= utc(r1.known_at)):
            return None, [], ["EVENT_REVISION_CHAIN"]
    r, p = chain[-1]
    # Coverage must itself be a decision-vintage receipt attesting the complete
    # revision history through this decision. No archive reconstructed later.
    cover, err = _latest(coverage_rows, decision, 0, "EVENT_COVERAGE")
    if err:
        return None, [], [err]
    cov, cp = cover
    if (cp.get("complete") is not True or cp.get("complete_through") is None
            or utc(cp["complete_through"]) != decision
            or type(cp.get("latest_revision")) is not int
            or cp["latest_revision"] != revisions
            or cp.get("head_receipt_sha256") != r.receipt_sha256):
        return None, [], ["EVENT_COVERAGE_MISMATCH"]
    return (r, p), [rr.receipt_sha256 for rr, _ in chain]+[cov.receipt_sha256], []


def _returns(p, r, asset_id):
    keys = ("coin_24h", "btc_24h", "eth_24h", "peers_24h")
    vals = [p.get(k) for k in keys]
    peers = p.get("peer_assets")
    if (not all(finite(v) and v >= -1 for v in vals)
            or not isinstance(peers, list) or not peers
            or not all(good_text(x) for x in peers)
            or len(set(peers)) != len(peers) or asset_id in peers
            or p.get("historically_eligible_peers") is not True
            or not p.get("window_start") or not p.get("window_end")
            or utc(p["window_end"]) != utc(r.event_at)
            or utc(p["window_end"])-utc(p["window_start"]) != timedelta(hours=24)):
        return None
    coin, btc, eth, peer = vals
    d_coin, d_btc, d_eth, d_peer = map(decimal_number, (coin, btc, eth, peer))
    weakness = max(d_coin-d_btc, d_coin-d_eth, d_coin-d_peer)
    return (weakness, d_peer) if weakness.is_finite() else None


def _funding(p, r):
    rate = p.get("rate")
    if (not finite(rate) or p.get("actual_settlement") is not True
            or p.get("latest_confirmed") is not True
            or not p.get("settlement_at")
            or utc(p["settlement_at"]) > utc(r.event_at)):
        return None
    return rate


def _oi(p, r):
    a, b = p.get("start_oi"), p.get("end_oi")
    if (not finite(a) or not finite(b) or a <= 0 or b < 0
            or not good_text(p.get("oi_unit"))
            or not p.get("window_start") or not p.get("window_end")
            or utc(p["window_end"]) != utc(r.event_at)
            or utc(p["window_end"])-utc(p["window_start"]) != timedelta(hours=24)):
        return None
    da, db = map(decimal_number, (a, b))
    change = (db-da)/da
    return change if change.is_finite() else None


def _blank(c, reasons):
    return {"candidate": asdict(c), "verdicts": dict.fromkeys(STRATEGIES, UNAVAILABLE),
            "reasons": list(reasons), "receipt_sha256": [], "metrics": {},
            "execution_authorized": False}


def _audit_one(c, rows, decision):
    result = _blank(c, [])
    reasons, used, metrics = result["reasons"], result["receipt_sha256"], result["metrics"]
    groups = {k: [] for k in KINDS}
    for r, p in rows:
        if _match(r, p, c):
            groups[r.kind].append((r, p))
    chain, hashes, errs = _event_chain(groups["EVENT"], groups["EVENT_COVERAGE"], decision)
    reasons.extend(errs); used.extend(hashes)
    snapshots = {}
    for label, age in (("SUPPLY", 24), ("IDENTITY", 1), ("MARKET", 1),
                       ("FUNDING", 1), ("OI", 1)):
        entry, err = _latest(groups[label], decision, age, label)
        if err:
            reasons.append(err)
        else:
            snapshots[label] = entry
            used.append(entry[0].receipt_sha256)
    if chain is None or not all(k in snapshots for k in ("SUPPLY", "IDENTITY", "MARKET")):
        return result
    _, ep = chain
    _, sp = snapshots["SUPPLY"]
    ir, ip = snapshots["IDENTITY"]
    mr, mp = snapshots["MARKET"]
    unit = ep["token_unit"]
    if any(p.get("token_unit") != unit for p in (sp, ip, mp)):
        reasons.append("TOKEN_UNIT_MISMATCH"); return result
    if (ip.get("status") != "TRADING" or ip.get("instrument_type") != "LINEAR_PERP"
            or ip.get("quote") != "USDT" or mp.get("quote") != "USDT"
            or not ip.get("listed_at") or utc(ip["listed_at"], contextual=True) > utc(ir.event_at)
            or (ip.get("delisting_at") is not None and utc(ip["delisting_at"]) <= decision)):
        reasons.append("HISTORICAL_TRADABILITY_UNPROVEN"); return result
    if not finite(mp.get("mark_price")) or mp["mark_price"] <= 0:
        reasons.append("MARK_PRICE_INVALID"); return result
    circulating = sp.get("circulating_tokens")
    if not finite(circulating) or circulating <= 0:
        reasons.append("CIRCULATING_SUPPLY_INVALID"); return result
    fraction = Decimal(0)
    if ep["status"] == "SCHEDULED":
        release = utc(ep["release_at"])
        if decision < release <= decision+timedelta(days=7):
            fraction = decimal_number(ep["unlock_tokens"])/decimal_number(circulating)
    if not fraction.is_finite() or not finite(float(fraction)):
        reasons.append("UNLOCK_FRACTION_INVALID"); return result
    metrics.update(unlock_fraction=float(fraction), revision=ep["revision"])
    result["verdicts"]["RF01"] = PASS if fraction >= Decimal("0.05") else KILL
    rel = _returns(mp, mr, c.asset_id)
    if rel is None:
        reasons.append("RELATIVE_RETURN_INVALID"); return result
    weakness, peers = rel
    if not finite(float(weakness)):
        reasons.append("RELATIVE_RETURN_INVALID"); return result
    metrics.update(weakness=float(weakness), peer_return=float(peers))
    cap, fdv = sp.get("market_cap"), sp.get("fdv")
    if not (finite(cap) and finite(fdv) and 0 < cap <= fdv):
        reasons.append("FLOAT_INVALID")
    else:
        ratio = decimal_number(cap)/decimal_number(fdv)
        if not ratio.is_finite() or not 0 < ratio <= 1:
            reasons.append("FLOAT_INVALID")
        else:
            metrics["float_ratio"] = float(ratio)
            result["verdicts"]["RF05"] = PASS if ratio <= Decimal("0.2") and fraction >= Decimal("0.05") and weakness <= Decimal("-0.02") else KILL
    if "FUNDING" not in snapshots or "OI" not in snapshots:
        return result
    fr, fp = snapshots["FUNDING"]
    oi_r, oi_p = snapshots["OI"]
    if fp.get("token_unit") != unit or oi_p.get("token_unit") != unit:
        reasons.append("MARKET_FACTOR_UNIT_MISMATCH"); return result
    rate, oi = _funding(fp, fr), _oi(oi_p, oi_r)
    if rate is None or oi is None or not finite(float(oi)):
        reasons.append("FUNDING_OR_OI_INVALID"); return result
    metrics.update(funding_rate=rate, oi_change=float(oi))
    result["verdicts"]["RF02"] = (PASS if fraction >= Decimal("0.05") and weakness <= Decimal("-0.02") and
                                    rate > 0 and oi > 0 and peers >= 0 else KILL)
    return result


def audit(candidates, receipts, decision_at):
    """Research-only coverage audit. Malformed global receipt quarantines entire input.

    Exact duplicate source receipts are counted once. Distinct competing same-
    revision or same-timestamp receipts fail closed. No result or trade ledger.
    """
    decision = utc(decision_at)
    requested = list(candidates); receipts = list(receipts)
    for c in requested:
        if (not isinstance(c, Candidate) or c.venue not in VENUES
                or not all(good_text(v) for v in asdict(c).values())):
            raise ValueError("invalid candidate")
    counts = Counter(requested)
    seen, valid_rows, invalid, duplicates, excluded = set(), [], 0, 0, 0
    for r in receipts:
        try:
            p = inspect(r)
        except (ValueError, TypeError, KeyError, AttributeError, OverflowError):
            invalid += 1
            continue
        if r.receipt_sha256 in seen:
            duplicates += 1
            continue
        seen.add(r.receipt_sha256)
        if utc(r.known_at) > decision:
            excluded += 1
            continue
        valid_rows.append((r, p))
    results = []
    for c in counts:
        if invalid or counts[c] > 1:
            reasons = []
            if invalid:
                reasons.append("INVALID_RECEIPT_BATCH")
            if counts[c] > 1:
                reasons.append("DUPLICATE_CANDIDATE")
            row = _blank(c, reasons)
        else:
            try:
                row = _audit_one(c, valid_rows, decision)
            except (ValueError, TypeError, KeyError, AttributeError, OverflowError, ZeroDivisionError, InvalidOperation):
                row = _blank(c, ["MALFORMED_OR_NUMERIC_CANDIDATE"])
        results.append(row)
    summary = {k: dict.fromkeys((PASS, KILL, UNAVAILABLE), 0) for k in STRATEGIES}
    for row in results:
        for k, v in row["verdicts"].items():
            summary[k][v] += 1
    return {"decision_at": decision_at, "execution_authorized": False,
            "coverage": {"requested_candidates": len(requested), "unique_candidates": len(counts),
                         "duplicate_candidates": len(requested)-len(counts),
                         "input_receipts": len(receipts), "unique_valid_receipts": len(seen),
                         "invalid_receipts": invalid, "duplicate_receipts": duplicates,
                         "postdecision_receipts_excluded": excluded,
                         "complete_candidates": sum(all(v != UNAVAILABLE for v in r["verdicts"].values()) for r in results),
                         "verdict_counts": summary},
            "rows": results}
