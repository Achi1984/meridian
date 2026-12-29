"""RF18–RF20: deterministic synthetic matched-opportunity replay diagnostics.

No data download, order routing, real account data, portfolio simulation, actual
PnL, or 2027 data. A caller-supplied digest/coverage assertion is not evidence
of external publication, trusted preregistration or complete historical receipts.
"""
from collections import Counter, defaultdict
from datetime import timedelta
from decimal import Context, Decimal, ROUND_HALF_EVEN, localcontext
from fractions import Fraction
import hashlib
import hmac
import importlib.util
import json
from pathlib import Path
import re

_spec = importlib.util.spec_from_file_location(
    "rf01_15_paired_reference", Path(__file__).resolve().parents[1] / "rf01-15" / "rf.py")
rf = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(rf)

SCHEMA = "RF18_20_SYNTHETIC_PAIRED_V2"
CAPITAL = Fraction(1000)
EVENT_FAMILIES = ("RF01", "RF02", "RF05")
FAMILIES = (*EVENT_FAMILIES, "RF03", "OTHER")
REQUIRED = rf.REQUIRED
PASS, KILL, WARN, UNAVAILABLE = rf.PASS, rf.KILL, rf.WARN, rf.UNAVAILABLE


def _text(value):
    if not isinstance(value, str) or not value.strip() or value != value.strip():
        raise ValueError("nonempty stable identity required")
    return value


def _number(value):
    if not rf.number(value):
        raise ValueError("finite numeric receipt required")
    return Fraction(Decimal(str(value)))


def _nonnegative(value):
    out = _number(value)
    if out < 0:
        raise ValueError("negative cost")
    return out


def _positive(value):
    out = _number(value)
    if out <= 0:
        raise ValueError("positive price/budget required")
    return out


def _ts(value):
    return rf.timestamp(value)


def _utc(value):
    return _ts(value).isoformat()


def _sha(value):
    if not isinstance(value, str) or re.fullmatch(r"[a-f0-9]{64}", value) is None:
        raise ValueError("SHA256 receipt required")
    return value


def _digest(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True, separators=(",", ":"),
                                     allow_nan=False).encode()).hexdigest()


def freeze(opportunities, *, strategy_id, strategy_family, venue, frozen_at, notional_usdt,
           risk_usdt, roster_complete, synthetic_only):
    """Build a deterministic synthetic replay manifest, NOT preregistration proof.

    Declared freeze timing is a fixture consistency check only; a digest can
    be constructed retrospectively and cannot prove when a decision was made.
    No parameter selection; fixed strategy family/venue, same IDs and unit costs.
    External preregistration, gate provenance and independently verified coverage
    would be mandatory for real research; this function authorizes none.
    """
    if synthetic_only is not True or roster_complete is not True:
        raise ValueError("synthetic complete roster only")
    strategy_id, venue = _text(strategy_id), _text(venue)
    if strategy_family not in FAMILIES:
        raise ValueError("explicit strategy family required")
    named_family = re.match(r"^(RF0[1235])(?:$|[^0-9])", strategy_id.upper())
    if named_family and named_family.group(1) != strategy_family:
        raise ValueError("strategy name/family mismatch")
    if venue not in ("OKX", "BINANCE"):
        raise ValueError("venue outside frozen universe")
    frozen = _ts(frozen_at)
    notional, risk = _positive(notional_usdt), _positive(risk_usdt)
    if notional > CAPITAL or risk > CAPITAL:
        raise ValueError("fixed budget exceeds 1000 USDT")
    if not isinstance(opportunities, list) or not opportunities:
        raise ValueError("complete nonempty roster required")
    rows, seen, identities, events = [], set(), set(), set()
    for source in opportunities:
        if not isinstance(source, dict):
            raise ValueError("invalid opportunity")
        ident = _text(source["opportunity_id"])
        asset, instrument = _text(source["asset_id"]), _text(source["instrument_id"])
        if (source["strategy_id"] != strategy_id or source["strategy_family"] != strategy_family
                or source["venue"] != venue):
            raise ValueError("mixed strategy/venue; analyze separately")
        side = source["side"]
        if side not in ("LONG", "SHORT"):
            raise ValueError("invalid direction")
        event_id = source.get("event_id")
        if strategy_family in EVENT_FAMILIES and event_id is None:
            raise ValueError("RF01/02/05 require stable event identity")
        if event_id is not None:
            event_key = (asset, _text(event_id))
            if event_key in events:
                raise ValueError("duplicate event per asset in venue")
            events.add(event_key)
        decision, entry, end, gate_known = (
            _ts(source[k]) for k in ("decision_at", "entry_at", "exit_at", "gate_known_at"))
        if decision.minute or decision.second or decision.microsecond:
            raise ValueError("hourly decision required")
        if entry != decision + timedelta(hours=1) or end != entry + timedelta(hours=24):
            raise ValueError("expected next-hour fill plus fixed 24-hour hold")
        if frozen > decision or not frozen <= gate_known <= decision:
            raise ValueError("inconsistent declared replay/gate timeline")
        economic = (asset, decision)
        if ident in seen or economic in identities:
            raise ValueError("duplicate opportunity/economic signal")
        seen.add(ident)
        identities.add(economic)
        if source.get("unit") != "USDT" or _number(source["notional_usdt"]) != notional or _number(source["risk_usdt"]) != risk:
            raise ValueError("inconsistent fixed capital/notional/risk")
        validated = rf.validate(source["checks"])
        rows.append({
            "opportunity_id": ident, "asset_id": asset, "instrument_id": instrument,
            "strategy_id": strategy_id, "strategy_family": strategy_family, "venue": venue, "side": side,
            "event_id": event_id, "decision_at": decision.isoformat(),
            "entry_at": entry.isoformat(), "exit_at": end.isoformat(),
            "gate_known_at": gate_known.isoformat(),
            "gate_receipt_sha256": _sha(source["gate_receipt_sha256"]),
            "checks": validated["checks"], "unit": "USDT",
            "notional_usdt": notional_usdt, "risk_usdt": risk_usdt})
    rows.sort(key=lambda r: (r["decision_at"], r["opportunity_id"]))
    body = {"schema": SCHEMA, "synthetic_only": True, "roster_complete": True,
            "preregistration_proven": False, "strategy_id": strategy_id,
            "strategy_family": strategy_family, "venue": venue, "frozen_at": frozen.isoformat(),
            "notional_usdt": notional_usdt, "risk_usdt": risk_usdt, "rows": rows}
    return {**body, "manifest_sha256": _digest(body)}


def _scope(manifest, expected_sha256):
    if not isinstance(manifest, dict):
        raise ValueError("missing frozen manifest")
    proof = _sha(expected_sha256)
    body = {k: v for k, v in manifest.items() if k != "manifest_sha256"}
    if not hmac.compare_digest(_digest(body), proof) or manifest.get("manifest_sha256") != proof:
        raise ValueError("manifest digest mismatch")
    if body.get("schema") != SCHEMA:
        raise ValueError("wrong frozen protocol")
    rebuilt = freeze(body["rows"], strategy_id=body["strategy_id"],
                     strategy_family=body["strategy_family"], venue=body["venue"],
                     frozen_at=body["frozen_at"], notional_usdt=body["notional_usdt"],
                     risk_usdt=body["risk_usdt"], roster_complete=body["roster_complete"],
                     synthetic_only=body["synthetic_only"])
    if rebuilt != manifest:
        raise ValueError("noncanonical or malformed frozen manifest")
    return rebuilt


def _funding(outcome, row, quantity, observed):
    """Use each settlement separately: netting positive/negative first is wrong."""
    if outcome.get("funding_schedule_complete") is not True:
        raise ValueError("missing affirmative settlement coverage")
    schedule = outcome.get("expected_settlement_at")
    actual = outcome.get("funding_settlements")
    if not isinstance(schedule, list) or not isinstance(actual, list):
        raise ValueError("missing explicit settlement schedule or records")
    start, end = _ts(row["entry_at"]), _ts(row["exit_at"])
    expected = {_ts(v) for v in schedule}
    if len(expected) != len(schedule) or any(not start < t < end for t in expected):
        raise ValueError("duplicate, out-of-window or fill-order-ambiguous settlement")
    seen, income, expense = set(), Fraction(0), Fraction(0)
    for f in actual:
        t, known = _ts(f["settlement_at"]), _ts(f["known_at"])
        if t not in expected or t in seen or not t <= known <= observed:
            raise ValueError("incomplete or conflicting settlement")
        if (f.get("rate_kind") != "REALIZED" or f["rate_unit"] != "FRACTION" or f["unit"] != "USDT"
                or f["venue"] != row["venue"] or f["instrument_id"] != row["instrument_id"]):
            raise ValueError("realized funding rate/unit/identity required")
        rate = _number(f["rate"])
        mark_notional = quantity * _positive(f["mark_price_usdt"])
        cash = mark_notional * rate * (1 if row["side"] == "SHORT" else -1)
        income += max(cash, Fraction(0))
        expense += max(-cash, Fraction(0))
        seen.add(t)
    if seen != expected:
        raise ValueError("missing actual settlements")
    return income, expense


def _receipt(row, outcome, notional):
    if not isinstance(outcome, dict) or outcome.get("synthetic_only") is not True:
        raise ValueError("only synthetic outcome receipts accepted")
    if (outcome["opportunity_id"] != row["opportunity_id"]
            or outcome["asset_id"] != row["asset_id"] or outcome["strategy_id"] != row["strategy_id"]
            or outcome["strategy_family"] != row["strategy_family"] or outcome["event_id"] != row["event_id"]
            or outcome["venue"] != row["venue"] or outcome["instrument_id"] != row["instrument_id"]
            or outcome["side"] != row["side"] or outcome["unit"] != "USDT"
            or _number(outcome["notional_usdt"]) != notional
            or _number(outcome["risk_usdt"]) != _number(row["risk_usdt"])
            or _utc(outcome["entry_at"]) != row["entry_at"] or _utc(outcome["exit_at"]) != row["exit_at"]):
        raise ValueError("outcome does not bind frozen opportunity")
    observed = _ts(outcome["known_at"])
    if observed < _ts(row["exit_at"]):
        raise ValueError("outcome coverage declared before exit")
    if outcome.get("status") == UNAVAILABLE:
        _text(outcome["unavailable_reason"])
        allowed = {"opportunity_id", "asset_id", "strategy_id", "strategy_family", "event_id", "venue", "instrument_id",
                   "side", "unit", "notional_usdt", "risk_usdt", "entry_at", "exit_at",
                   "known_at", "synthetic_only", "status", "unavailable_reason"}
        if set(outcome) != allowed:
            raise ValueError("unavailable receipt must contain no economic inputs")
        return None
    if outcome.get("status") != "KNOWN":
        raise ValueError("explicit KNOWN or UNAVAILABLE outcome required")
    if outcome.get("price_basis") != "MID_TO_MID_BEFORE_EXECUTION_AND_FUNDING":
        raise ValueError("unknown gross outcome basis")
    entry, exit_ = _positive(outcome["entry_mid_usdt"]), _positive(outcome["exit_mid_usdt"])
    quantity = notional / entry
    gross = quantity * (exit_ - entry) * (1 if row["side"] == "LONG" else -1)
    execution = sum((_nonnegative(outcome[k]) for k in
                     ("entry_fee_usdt", "exit_fee_usdt", "entry_spread_slippage_usdt",
                      "exit_spread_slippage_usdt")), Fraction(0))
    income, expense = _funding(outcome, row, quantity, observed)
    adverse = execution + expense
    return {"gross_price_usdt": gross, "execution_cost_usdt": execution,
            "favorable_funding_usdt": income, "adverse_funding_usdt": expense,
            "base_net_usdt": gross + income - adverse,
            "double_adverse_net_usdt": gross + income - 2*adverse}


def _comparability(checks):
    # A KILL combined with an unavailable/warning check is not a clean rejection.
    if UNAVAILABLE in checks.values():
        return UNAVAILABLE
    if WARN in checks.values():
        return WARN
    return rf.validate(checks)["verdict"]


def _week(row):
    # Fixed realized-exit UTC ISO week; do not choose best anchor post hoc.
    y, w, _ = _ts(row["exit_at"]).isocalendar()
    return f"{y}-W{w:02d}"


def _overlap(rows):
    """Half-open windows; no shared-book inference even when endpoints touch."""
    active, conflicts = [], set()
    for row in sorted(rows, key=lambda r: (r["entry_at"], r["opportunity_id"])):
        start = _ts(row["entry_at"])
        active = [r for r in active if _ts(r["exit_at"]) > start]
        if active:
            conflicts.add(row["opportunity_id"])
            conflicts.update(r["opportunity_id"] for r in active)
        active.append(row)
    return sorted(conflicts)


def _totals(rows):
    if not rows:
        return {"opportunities": 0, "pass_count": 0, "kill_count": 0,
                "baseline_base_usdt": None, "overlay_base_usdt": None,
                "delta_base_usdt": None, "baseline_double_adverse_usdt": None,
                "overlay_double_adverse_usdt": None, "delta_double_adverse_usdt": None}
    passed = [r for r in rows if r["comparable_gate"] == PASS]
    base = sum((r["economics"]["base_net_usdt"] for r in rows), Fraction(0))
    stress = sum((r["economics"]["double_adverse_net_usdt"] for r in rows), Fraction(0))
    obase = sum((r["economics"]["base_net_usdt"] for r in passed), Fraction(0))
    ostress = sum((r["economics"]["double_adverse_net_usdt"] for r in passed), Fraction(0))
    # Direct KILL-row calculation, exact rational arithmetic; no cancellation
    # after subtraction of separately rounded large arm totals.
    base_delta = sum((_delta(r, "base_net_usdt") for r in rows), Fraction(0))
    stress_delta = sum((_delta(r, "double_adverse_net_usdt") for r in rows), Fraction(0))
    if base + base_delta != obase or stress + stress_delta != ostress:
        raise ValueError("paired arithmetic does not reconcile")
    return {"opportunities": len(rows), "pass_count": len(passed), "kill_count": len(rows)-len(passed),
            "baseline_base_usdt": base, "overlay_base_usdt": obase, "delta_base_usdt": base_delta,
            "baseline_double_adverse_usdt": stress, "overlay_double_adverse_usdt": ostress,
            "delta_double_adverse_usdt": stress_delta}


def _delta(row, key):
    if row["comparable_gate"] == PASS:
        return Fraction(0)
    if row["comparable_gate"] == KILL:
        return -row["economics"][key]
    raise ValueError("delta requires a comparable PASS/KILL row")


def _trim(rows, score, group):
    scores = defaultdict(Fraction)
    for r in rows:
        scores[group(r)] += score(r)
    top = sorted(scores, key=lambda k: (-scores[k], k))[:5]
    removed = set(top)
    keep = [r for r in rows if group(r) not in removed]
    return {"removed_groups": top, "removed_opportunities": len(rows)-len(keep), **_totals(keep)}


def _attribution(rows):
    """Primary comparator fixed. Distinct co-blocked sets never counted twice."""
    buckets = defaultdict(list)
    for row in rows:
        if row["comparable_gate"] == KILL:
            names = tuple(k for k in REQUIRED if row["checks"][k] == KILL)
            buckets[names].append(row)
    result = []
    for names in sorted(buckets):
        group = buckets[names]
        result.append({"blocking_checks": list(names), "opportunities": len(group),
                       "delta_base_usdt": sum((_delta(r, "base_net_usdt") for r in group), Fraction(0)),
                       "delta_double_adverse_usdt": sum((_delta(r, "double_adverse_net_usdt") for r in group), Fraction(0))})
    exclusive = {k: {"total_rejections_involving_check": sum(len(xs) for names,xs in buckets.items() if k in names),
                     "exclusive_rejections": len(buckets.get((k,), [])),
                     "exclusive_delta_base_usdt": sum((_delta(r,"base_net_usdt") for r in buckets.get((k,), [])), Fraction(0)),
                     "exclusive_delta_double_adverse_usdt": sum((_delta(r,"double_adverse_net_usdt") for r in buckets.get((k,), [])), Fraction(0))}
                 for k in REQUIRED}
    return {"joint_rejection_sets": result, "exclusive_leave_one_out_effects": exclusive,
            "interpretation": "Exclusive delta is the contribution of retaining the sole blocking check, opposite of removing it. Descriptive overlap, no alternative-filter selection or causal attribution."}


def _money_string(value):
    """Render exact terminating decimals; otherwise 80 significant digits.

    All decisions, sums, rankings and attribution happen beforehand in exact
    rational arithmetic. No economic amount is rounded or quantized in that
    arithmetic; display-only rounding of recurring decimals may differ at the
    final displayed digit when totals are manually recombined.
    """
    denom = value.denominator
    twos = fives = 0
    while denom % 2 == 0:
        twos += 1
        denom //= 2
    while denom % 5 == 0:
        fives += 1
        denom //= 5
    if denom == 1:
        scale = max(twos, fives)
        coefficient = value.numerator * 2**(scale-twos) * 5**(scale-fives)
        number = Decimal(coefficient).as_tuple()
        return str(Decimal((number.sign, number.digits, number.exponent-scale)))
    with localcontext(Context(prec=80, rounding=ROUND_HALF_EVEN)):
        return str(Decimal(value.numerator) / Decimal(value.denominator))


def _output(value):
    """Render internal exact rational amounts as decimal strings."""
    if isinstance(value, Fraction):
        return _money_string(value)
    if isinstance(value, dict):
        return {k: _output(v) for k,v in value.items()}
    if isinstance(value, list):
        return [_output(v) for v in value]
    return value


def evaluate(manifest, outcomes, *, expected_manifest_sha256, synthetic_only):
    """Compare RF15 vs its identical baseline, never promote a strategy.

    Outcomes include every frozen ID (even UNAVAILABLE), one common modeled
    outcome per ID. Known KILL outcomes contribute the counterfactual difference;
    WARN/UNAVAILABLE are excluded from matched attribution, not represented by
    synthetic zero-profit trades or credited avoided losses. Unknown/missing
    inputs or overlapping intervals block any complete paired diagnostic.
    Malformed inputs raise ValueError/KeyError/TypeError and produce no report.
    """
    if synthetic_only is not True:
        raise ValueError("synthetic evaluation only")
    manifest = _scope(manifest, expected_manifest_sha256)
    if not isinstance(outcomes, list):
        raise ValueError("outcome roster required")
    supplied = {}
    for value in outcomes:
        ident = _text(value["opportunity_id"])
        if ident in supplied:
            raise ValueError("duplicate outcome")
        supplied[ident] = value
    if set(supplied) != {r["opportunity_id"] for r in manifest["rows"]}:
        raise ValueError("missing or extra outcome IDs; explicit unavailable required")
    notional, risk = _positive(manifest["notional_usdt"]), _positive(manifest["risk_usdt"])
    rows, matched = [], []
    for row in manifest["rows"]:
        verdict = rf.validate(row["checks"])["verdict"]
        comparable = _comparability(row["checks"])
        econ = _receipt(row, supplied[row["opportunity_id"]], notional)
        record = {**row, "rf15_verdict": verdict, "comparable_gate": comparable,
                  "outcome_status": "KNOWN" if econ is not None else UNAVAILABLE,
                  "outcome_known_at": _utc(supplied[row["opportunity_id"]]["known_at"]),
                  "outcome_unavailable_reason": None if econ is not None else supplied[row["opportunity_id"]]["unavailable_reason"],
                  "economics": econ,
                  "baseline_modeled_outcome": econ is not None,
                  "overlay_modeled_outcome": comparable == PASS and econ is not None,
                  "stressed_loss_breaches_fixed_risk": None if econ is None else econ["double_adverse_net_usdt"] < -risk}
        rows.append(record)
        if econ is not None and comparable in (PASS, KILL):
            matched.append(record)
    overlap = _overlap(rows)
    complete = len(matched) == len(rows) and not overlap
    # Realized loss beyond fixed risk is retrospective evidence against eligibility,
    # not a reason to cherry-pick or alter the pre-entry gate verdict.
    risk_breaches = [r for r in rows if r["stressed_loss_breaches_fixed_risk"] is True]
    risk_budget_pass = None if any(r["economics"] is None for r in rows) else not risk_breaches
    if risk_breaches:
        risk_budget_pass = False
    exclusion_counts = Counter()
    for r in rows:
        if r["outcome_status"] != "KNOWN":
            exclusion_counts["outcome_unavailable"] += 1
        if r["comparable_gate"] not in (PASS, KILL):
            exclusion_counts["gate_"+r["comparable_gate"].lower()] += 1
    # Incomplete (but nonoverlapping) data are descriptive known-subset only.
    diagnostic = None
    if matched and not overlap:
        by_id = lambda r: r["opportunity_id"]
        baseline = lambda r: r["economics"]["base_net_usdt"]
        improvement = lambda r: _delta(r,"base_net_usdt")
        diagnostic = {
            "scope": "complete_synthetic_roster" if complete else "incomplete_known_subset_only",
            **_totals(matched),
            "stress_after_common_removals": {
                "baseline_best_5_trades": _trim(matched, baseline, by_id),
                "baseline_best_5_weeks": _trim(matched, baseline, _week),
                "incremental_best_5_opportunities": _trim(matched, improvement, by_id),
                "incremental_best_5_weeks": _trim(matched, improvement, _week)},
            "filter_attribution": _attribution(matched)}
    return _output({
        "synthetic_only": True, "execution_authorized": False, "actual_pnl_available": False,
        "portfolio_backtest_available": False, "real_data_admissible": False,
        "preregistration_proven": False, "eligible_for_research": False,
        "risk_budget_pass": risk_budget_pass,
        "risk_breach_opportunity_ids": [r["opportunity_id"] for r in risk_breaches],
        "risk_breach_overlay_count": sum(r["overlay_modeled_outcome"] for r in risk_breaches),
        "money_arithmetic": "EXACT_RATIONAL; DECIMAL_DISPLAY_80_SIGNIFICANT_DIGITS_IF_RECURRING",
        "manifest_sha256": manifest["manifest_sha256"],
        "reserved_equity_usdt": CAPITAL, "fixed_notional_usdt": notional, "fixed_risk_usdt": risk,
        "evidence_status": "SYNTHETIC_DIAGNOSTIC_ONLY" if complete and risk_budget_pass else "INSUFFICIENT_EVIDENCE",
        "registered_opportunities": len(rows), "known_baseline_outcomes": sum(r["baseline_modeled_outcome"] for r in rows),
        "known_overlay_outcomes": sum(r["overlay_modeled_outcome"] for r in rows),
        "gate_counts": {v: sum(r["rf15_verdict"] == v for r in rows) for v in (PASS,KILL,WARN,UNAVAILABLE)},
        "comparable_gate_counts": {v: sum(r["comparable_gate"] == v for r in rows) for v in (PASS,KILL,WARN,UNAVAILABLE)},
        "matched_known_opportunities": len(matched),
        "exclusion_counts": dict(sorted(exclusion_counts.items())),
        "overlapping_opportunity_ids": overlap, "additive_diagnostics": diagnostic,
        "rows": rows})
