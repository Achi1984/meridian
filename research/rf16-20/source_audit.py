"""RF16–17 offline source-coverage audit, deliberately not a backtester.

Uses the frozen RF01/02/05 snapshot validator; supplies independent coverage prerequisites for RF03. Input
manifests and source bytes can be checked for integrity, never authenticated
by self-assertion. The only supported mode is synthetic diagnostic evidence.
The caller must independently verify original publications, archive vintages,
identity maps and exhaustive universe/schedule rosters before ANY real use.
"""
from collections import Counter
from dataclasses import asdict
from datetime import timedelta
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import sys

# Reuse, don't alter, the frozen reference. Load it under a local namespace.
_ROOT = Path(__file__).resolve().parents[1] / "rf01-15-next"
_spec = importlib.util.spec_from_file_location("rf16_frozen_receipts", _ROOT / "receipts.py")
legacy = importlib.util.module_from_spec(_spec)
sys.modules[_spec.name] = legacy
_spec.loader.exec_module(legacy)
Candidate, Receipt, create_receipt = legacy.Candidate, legacy.Receipt, legacy.create_receipt
PASS, KILL, UNAVAILABLE = legacy.PASS, legacy.KILL, legacy.UNAVAILABLE
STRATEGIES = legacy.STRATEGIES
HOUR = timedelta(hours=1)


def _sha(b):
    return sha256(b).hexdigest()


def _canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True,
                      allow_nan=False).encode("ascii")


def manifest_digest(*, payload, source_bytes):
    """Canonical structural manifest; caller must independently pin expected digest.

    This is not a trusted signature, nor a historical-vintage/completeness proof.
    Raw bytes are local caller-supplied bytes only. No fetching or persistence.
    """
    if not isinstance(source_bytes, dict) or not source_bytes:
        raise ValueError("nonempty source archive required")
    for key, blob in source_bytes.items():
        if not isinstance(blob, bytes) or not blob or key != _sha(blob):
            raise ValueError("source byte hash mismatch")
    return _sha(_canonical({"schema":"RF16-17-v1", "payload":payload,
                            "source_sha256":sorted(source_bytes)}))


def _sealed(payload, source_bytes, expected_manifest_sha256):
    if not legacy.hash_valid(expected_manifest_sha256):
        raise ValueError("missing manifest pin")
    if manifest_digest(payload=payload, source_bytes=source_bytes) != expected_manifest_sha256:
        raise ValueError("manifest pin mismatch")


def _at(value):
    return legacy.utc(value)


def _hour(value):
    t = _at(value)
    if (t.minute, t.second, t.microsecond) != (0, 0, 0):
        raise ValueError("not an hourly decision")
    if t+25*HOUR >= legacy.LOCK:
        raise ValueError("terminal crosses reserved 2027 window")
    return t


def _ts(t):
    return t.isoformat().replace("+00:00", "Z")


def _ceil_hour(t):
    floor = t.replace(minute=0, second=0, microsecond=0)
    return floor if floor == t else floor+HOUR


def _receipt_payload(row, source_bytes):
    p = legacy.inspect(row)
    if row.source_sha256 not in source_bytes:
        raise ValueError("receipt source bytes missing")
    return p


def _actual(actual, candidate, source_bytes, expected_sha):
    """Validate retrospective release/cancellation proof separately from decisions.

    A timestamped transfer alone is not proof of vesting or tradable circulation;
    external audit of contract mapping and release semantics remains mandatory.
    """
    if not isinstance(actual, dict) or _sha(_canonical(actual)) != expected_sha:
        return None
    if actual.get("source_sha256") not in source_bytes or not legacy.good_text(actual.get("locator")):
        return None
    if (actual.get("asset_id"), actual.get("event_id")) != (candidate.asset_id, candidate.event_id):
        return None
    occurred, published, known = map(_at, (actual["event_at"], actual["published_at"], actual["known_at"]))
    if not occurred <= published <= known or not legacy.good_text(actual.get("token_unit")):
        return None
    if actual.get("evidence_kind") not in ("RELEASE_ATTESTATION", "MAPPED_FINALIZED_VESTING_EVENT"):
        return None
    amount = actual.get("actual_tokens")
    if not legacy.finite(amount) or actual.get("complete") is not True:
        return None
    if actual.get("status") == "RELEASED" and amount > 0:
        return actual
    if actual.get("status") == "CANCELLED" and amount == 0:
        return actual
    return None


def _schedule_hours(events, candidate):
    """Union of every revision's potential hourly observations as-known then.

    Revision chronology/completeness is still checked by the frozen snapshot
    auditor, which requires an event-coverage receipt at each decision hour.
    An independent pre-registration/roster must prove no omitted cases.
    """
    history = sorted(((r, p) for r, p in events if r.kind == "EVENT"
                      and p.get("asset_id") == candidate.asset_id
                      and p.get("event_id") == candidate.event_id),
                     key=lambda rp: (_at(rp[0].known_at), rp[1].get("revision", 0)))
    if not history:
        raise ValueError("event chain absent")
    if [p.get("revision") for _, p in history] != list(range(1, len(history)+1)):
        raise ValueError("incomplete/ambiguous revision chain")
    if any(not legacy._valid_event(p) for _, p in history):
        raise ValueError("invalid revision")
    for (r0,p0),(r1,p1) in zip(history,history[1:]):
        if (p1.get("supersedes") != r0.receipt_sha256 or p0.get("token_unit") != p1.get("token_unit")
                or _at(r1.event_at)<_at(r0.event_at) or _at(r1.published_at)<_at(r0.published_at)
                or _at(r1.known_at)<=_at(r0.known_at)):
            raise ValueError("broken revision chronology")
    hours = set()
    for n,(r,p) in enumerate(history):
        if p["status"] != "SCHEDULED":
            continue
        release = _at(p["release_at"])
        start = _ceil_hour(max(_at(r.known_at), release-timedelta(days=7)))
        cutoff = min(release, _at(history[n+1][0].known_at)) if n+1 < len(history) else release
        while start < cutoff:
            if start+25*HOUR >= legacy.LOCK:
                raise ValueError("decision terminal crosses 2027")
            hours.add(start)
            start += HOUR
    return sorted(hours), history


def audit_events(*, candidate, receipts, decision_hours, actual, source_bytes,
                 expected_manifest_sha256, synthetic_only=False):
    """RF16: exhaustive as-known decisions for one immutable asset/event/venue.

    Preserve first PASS per original strategy, block any earlier UNAVAILABLE
    (cannot know first eligible). Later-known actual release can only annotate a
    selected row, never determine its candidate status, date, threshold or score.
    `decision_hours` is a frozen roster; it must exactly match all potential
    hours induced by the supplied revision history. Not a real eligibility gate.
    """
    blank={"verdict":"UNAVAILABLE", "synthetic_only":True, "actual_pnl_available":False,
           "historical_admission":False, "execution_authorized":False, "reason":"INVALID_INPUT",
           "strategies":{}, "decision_count":0}
    if synthetic_only is not True:
        return blank
    try:
        if not isinstance(candidate, Candidate) or candidate.venue not in legacy.VENUES or not all(legacy.good_text(v) for v in asdict(candidate).values()):
            raise ValueError("bad candidate")
        receipt_ids=[r.receipt_sha256 for r in receipts]
        if len(set(receipt_ids))!=len(receipt_ids):
            raise ValueError("duplicate receipt in frozen bundle")
        actual_sha=_sha(_canonical(actual)) if actual is not None else None
        payload={"kind":"EVENT_LEDGER", "candidate":asdict(candidate), "receipt_sha256":sorted(receipt_ids),
                 "decision_hours":list(decision_hours), "actual_sha256":actual_sha}
        _sealed(payload, source_bytes, expected_manifest_sha256)
        rows=[(r,_receipt_payload(r,source_bytes)) for r in receipts]
        for r,p in rows:
            if not legacy._match(r,p,candidate):
                raise ValueError("receipt outside scoped candidate identity")
        expected,history=_schedule_hours(rows,candidate)
        provided=[_hour(x) for x in decision_hours]
        if provided!=expected or not expected:
            return {**blank,"reason":"HOURLY_ROSTER_MISMATCH", "expected_hours":len(expected),
                    "decision_count":len(provided)}
        try:
            release=_actual(actual,candidate,source_bytes,actual_sha) if actual_sha is not None else None
        except (ValueError,TypeError,KeyError,AttributeError,OverflowError,ArithmeticError):
            release=None
        if release is not None and (release["token_unit"] != history[0][1].get("token_unit")
                                    or _at(release["event_at"]) < _at(history[0][0].published_at)):
            release=None
        # Keep all opportunity statuses, but freeze first eligible signal; no moving
        # entries after gaps or after later-revealed release outcome.
        first={s:None for s in STRATEGIES}; unknown_before={s:False for s in STRATEGIES}
        counts={s:Counter() for s in STRATEGIES}; blocked_after_pass={s:False for s in STRATEGIES}
        contract_ids=set()
        for t in provided:
            raw=legacy.audit([candidate],receipts,_ts(t))["rows"][0]
            # Refuse total supply, after-the-fact archive vintage or mismatched
            # contract identity. Legacy audit alone validates numerical fields.
            used=set(raw["receipt_sha256"])
            chosen={r.kind:(r,p) for r,p in rows if r.receipt_sha256 in used and r.kind not in ("EVENT","EVENT_COVERAGE")}
            try:
                ir,ip=chosen["IDENTITY"]
                if legacy.good_text(ip.get("contract_id")):
                    contract_ids.add(ip["contract_id"])
                sr,sp=chosen["SUPPLY"]; mr,mp=chosen["MARKET"]
                if (sp.get("supply_basis")!="CIRCULATING" or not _at(sr.event_at)<=_at(sp["archive_vintage_at"])<=_at(sr.known_at)
                        or not legacy.good_text(ip.get("contract_id")) or mp.get("contract_id")!=ip["contract_id"]
                        or (ip.get("delisting_at") is not None and _at(ip["delisting_at"])<=t+25*HOUR)):
                    raise ValueError("unproven supply or contract identity")
                if legacy.utc(ip["listed_at"],contextual=True)>_at(mp["window_start"]):
                    for sid in ("RF02","RF05"): raw["verdicts"][sid]=UNAVAILABLE
            except (ValueError,TypeError,KeyError,AttributeError):
                raw["verdicts"]=dict.fromkeys(STRATEGIES,UNAVAILABLE)
            if raw["verdicts"]["RF02"]!=UNAVAILABLE:
                try:
                    _,fp=chosen["FUNDING"]; _,op=chosen["OI"]
                    listed=legacy.utc(ip["listed_at"],contextual=True)
                    if (fp.get("contract_id")!=ip["contract_id"] or op.get("contract_id")!=ip["contract_id"]
                            or listed>_at(fp["settlement_at"]) or listed>_at(op["window_start"])
                            or fp.get("rate_unit")!="FRACTION" or op.get("oi_unit") not in ("CONTRACT","BASE_TOKEN")
                            or op.get("start_oi_unit")!=op["oi_unit"] or op.get("end_oi_unit")!=op["oi_unit"]):
                        raise ValueError("unproven funding/OI quantity units")
                except (ValueError,TypeError,KeyError,AttributeError):
                    raw["verdicts"]["RF02"]=UNAVAILABLE
            for s in STRATEGIES:
                verdict=raw["verdicts"][s]; counts[s][verdict]+=1
                if verdict == UNAVAILABLE and first[s] is None: unknown_before[s]=True
                if verdict == UNAVAILABLE and first[s] is not None: blocked_after_pass[s]=True
                if verdict==PASS and first[s] is None and not unknown_before[s]:
                    revision=raw["metrics"]["revision"]
                    announced=history[revision-1][1]
                    first[s]={"decision_at":_ts(t),"revision":revision,"planned_release_at":announced["release_at"],
                              "planned_unlock_tokens":announced["unlock_tokens"],"receipt_sha256":raw["receipt_sha256"]}
        # A migration/reused market identifier is ambiguous without a separately
        # frozen mapping. Never stitch positions across contract incarnations.
        if len(contract_ids)>1:
            return {**blank,"reason":"CONTRACT_ID_CHANGED","decision_count":len(provided)}
        out={}
        for s in STRATEGIES:
            selection = first[s]
            state=UNAVAILABLE if unknown_before[s] else PASS if selection else KILL
            # Post-hoc data coverage separate; cancellation never deletes pre-event signal.
            release_coverage = release is not None and (selection is None or _at(release["event_at"])>=_at(selection["decision_at"]))
            coverage_complete = not unknown_before[s] and not blocked_after_pass[s] and release_coverage
            out[s]={"selection_verdict":state,"first":selection,
                    "counts":{k:counts[s][k] for k in (PASS,KILL,UNAVAILABLE)},
                    "release_evidence_complete":release_coverage,"fixture_complete":coverage_complete,
                    "actual_status":release["status"] if release_coverage else None,
                    "actual_unlock_tokens":release["actual_tokens"] if release_coverage else None}
        return {**blank,"verdict":"PASS" if all(x["fixture_complete"] for x in out.values()) else UNAVAILABLE,
                "reason":"SYNTHETIC_COVERAGE_ONLY" if all(x["fixture_complete"] for x in out.values()) else "COVERAGE_GAPS",
                "manifest_sha256":expected_manifest_sha256,"decision_count":len(provided),"strategies":out}
    except (ValueError,TypeError,KeyError,AttributeError,OverflowError,ArithmeticError):
        return blank


def audit_funding_oi(*, identity, schedule, settlements, oi_endpoints, decision_at,
                     source_bytes, expected_manifest_sha256, synthetic_only=False):
    """RF17: exact schedule coverage and OI endpoint units without assuming 8h.

    Schedule roster as-known at decision has predecessor, actual settlement
    instants and next expected instant. Actual rates are never predictions. OI
    has exactly two separately timestamped endpoints 24h apart, common units
    and contract/instrument identity; quote-value OI isn't mixed with quantity.
    No market signal or backtest, no accounting of income or actual positions.
    """
    blank={"verdict":UNAVAILABLE,"reason":"INVALID_OR_MISSING","actual_pnl_available":False,
           "historical_admission":False,"execution_authorized":False,"synthetic_only":True}
    if synthetic_only is not True:
        return blank
    try:
        d=_hour(decision_at)
        payload={"kind":"FUNDING_OI_COVERAGE","identity":identity,"schedule":schedule,
                 "settlements":settlements,"oi_endpoints":oi_endpoints,"decision_at":decision_at}
        _sealed(payload,source_bytes,expected_manifest_sha256)
        keys=("asset_id","venue","instrument","token_unit","contract_id")
        ident=tuple(identity[k] for k in keys)
        if not all(legacy.good_text(v) for v in ident) or identity["venue"] not in legacy.VENUES or identity.get("instrument_type")!="LINEAR_PERP" or identity.get("quote")!="USDT" or identity.get("status")!="TRADING":
            raise ValueError("invalid venue identity")
        listed=legacy.utc(identity["listed_at"],contextual=True)
        delist=_at(identity["delisting_at"]) if identity.get("delisting_at") else None
        if delist is not None and delist<=d+25*HOUR:
            raise ValueError("not tradable through terminal")
        for row in [identity,schedule,*settlements,*oi_endpoints]:
            if tuple(row[k] for k in keys)!=ident or row.get("source_sha256") not in source_bytes or not legacy.good_text(row.get("locator")):
                raise ValueError("row/source identity mismatch")
            e,p,k=map(_at,(row["event_at"],row["published_at"],row["known_at"]))
            if not listed<=e<=p<=k<=d:
                raise ValueError("future, prelisting or inconsistent publication")
        if not all(d-_at(row["event_at"])<=HOUR for row in (identity,schedule)) or schedule.get("complete") is not True:
            raise ValueError("stale or incomplete independent schedule roster")
        prev=_at(schedule["previous_settlement_at"])
        nxt=_at(schedule["next_expected_at"])
        expected=[_at(t) for t in schedule["expected_settlements"]]
        if not expected or expected!=sorted(set(expected)) or not listed<=prev<expected[0]<=expected[-1]<=_at(schedule["event_at"])<=d<nxt:
            raise ValueError("invalid schedule bounds")
        times=[_at(r["settlement_at"]) for r in settlements]
        if times!=expected:
            return {**blank,"reason":"SETTLEMENT_ROSTER_MISMATCH","expected":len(expected),"received":len(times)}
        normalized=[]
        previous=prev
        for row,t in zip(settlements,times):
            if (row.get("rate_kind")!="REALIZED" or row.get("rate_unit")!="FRACTION" or not legacy.finite(row.get("rate"))
                    or _at(row["interval_start_at"])!=previous or _at(row["event_at"])!=t):
                raise ValueError("predicted/invalid rate or interval mismatch")
            normalized.append({"settlement_at":_ts(t),"interval_seconds":(t-previous).total_seconds(),"realized_rate":row["rate"]})
            previous=t
        if len(oi_endpoints)!=2:
            raise ValueError("OI requires two measured endpoints")
        a,b=oi_endpoints
        ta,tb=map(lambda r:_at(r["event_at"]),(a,b))
        if tb-ta!=timedelta(hours=24) or d-tb>HOUR or a.get("oi_unit") not in ("CONTRACT","BASE_TOKEN") or a.get("oi_unit")!=b.get("oi_unit"):
            raise ValueError("OI window/units mismatch")
        if not all(legacy.finite(r.get("oi")) for r in (a,b)) or a["oi"]<=0 or b["oi"]<0:
            raise ValueError("invalid OI quantity")
        return {**blank,"verdict":"PASS","reason":"SYNTHETIC_COVERAGE_ONLY","manifest_sha256":expected_manifest_sha256,
                "matched_settlements":len(normalized),"realized_intervals":normalized,"oi_unit":a["oi_unit"],
                "oi_start_at":_ts(ta),"oi_end_at":_ts(tb)}
    except (ValueError,TypeError,KeyError,AttributeError,OverflowError,ArithmeticError):
        return blank


def _cluster_count(firsts):
    """Conservative components: same asset, release UTC week, OR overlapping hold."""
    parent=list(range(len(firsts)))
    def root(n):
        while parent[n]!=n:
            parent[n]=parent[parent[n]]; n=parent[n]
        return n
    groups={}
    for i,(asset,entry) in enumerate(firsts):
        y,w,_=_at(entry["planned_release_at"]).isocalendar()
        for k in (("asset",asset),("week",y,w)):
            if k in groups:
                parent[root(i)]=root(groups[k])
            else:
                groups[k]=i
    # Fixed next-hour entry + 24-hour hold. A pair straddling a UTC week
    # boundary is not independent if its held windows overlap. As all holds
    # have equal duration, sorted intervals need only compare the preceding one.
    starts=sorted((_hour(entry["decision_at"])+HOUR,i) for i,(_,entry) in enumerate(firsts))
    previous=None
    for start,i in starts:
        if previous is not None and start<previous[0]+24*HOUR:
            parent[root(i)]=root(previous[1])
        previous=(start,i)
    return len({root(n) for n in range(len(firsts))})


def audit_event_dataset(*, bundles, roster, source_bytes, expected_manifest_sha256,
                        synthetic_only=False):
    """RF16 dataset roster, one full event ledger per venue/asset/event.

    This is still only structural synthetic coverage: an external independent
    source must prove the roster includes every historically eligible/delisted
    candidate. Repeated asset, same release-week or overlapping fixed holding
    windows are joined conservatively (connected components). Three *decision* calendar-year
    strata and thirty independent clusters per venue-strategy are fixed gates,
    not profitability criteria and never grounds for historical admission.
    """
    blank={"verdict":"INSUFFICIENT_EVIDENCE","historical_admission":False,"execution_authorized":False,
           "actual_pnl_available":False,"synthetic_only":True,"reason":"INVALID_OR_MISSING","venues":{}}
    if synthetic_only is not True:
        return blank
    try:
        expected=[asdict(c) for c in roster]
        keys=[(c.venue,c.asset_id,c.event_id) for c in roster]
        if not keys or len(set(keys))!=len(keys):
            raise ValueError("duplicate or empty event roster")
        got=[asdict(b["candidate"]) for b in bundles]
        if sorted(map(_canonical,got))!=sorted(map(_canonical,expected)):
            raise ValueError("dataset bundle roster mismatch")
        pins=[b["expected_manifest_sha256"] for b in bundles]
        if len(set(pins))!=len(pins) or not all(legacy.hash_valid(p) for p in pins):
            raise ValueError("duplicate or invalid bundle manifest")
        _sealed({"kind":"EVENT_DATASET","roster":sorted(expected,key=_canonical),"bundle_manifest_sha256":sorted(pins)},source_bytes,expected_manifest_sha256)
        grouped={v:{s:{"firsts":[],"complete":0,"missing":0} for s in STRATEGIES} for v,_,_ in keys}
        for b in bundles:
            c=b["candidate"]
            report=audit_events(candidate=c,receipts=b["receipts"],decision_hours=b["decision_hours"],actual=b["actual"],source_bytes=source_bytes,expected_manifest_sha256=b["expected_manifest_sha256"],synthetic_only=True)
            for s in STRATEGIES:
                slot=grouped[c.venue][s]; outcome=report["strategies"].get(s,{})
                if outcome.get("fixture_complete") is not True:
                    slot["missing"]+=1; continue
                slot["complete"]+=1
                if outcome.get("selection_verdict")==PASS and outcome.get("first") is not None:
                    slot["firsts"].append((c.asset_id,outcome["first"]))
        out={}
        for v,ss in grouped.items():
            out[v]={}
            for s,slot in ss.items():
                firsts=slot["firsts"]; clusters=_cluster_count(firsts)
                years=sorted({_at(entry["decision_at"]).year for _,entry in firsts})
                good=slot["missing"]==0 and clusters>=30 and len(years)>=3
                out[v][s]={"candidate_ledger_complete":slot["complete"],"missing_or_incomplete":slot["missing"],
                           "first_pass_events":len(firsts),"independent_fixture_clusters":clusters,
                           "decision_years":years,"synthetic_sample_gate":PASS if good else "INSUFFICIENT_EVIDENCE"}
        good=all(x["synthetic_sample_gate"]==PASS for ss in out.values() for x in ss.values())
        return {**blank,"verdict":PASS if good else "INSUFFICIENT_EVIDENCE",
                "reason":"SYNTHETIC_SAMPLE_COVERAGE_ONLY" if good else "COVERAGE_OR_SAMPLE_GAPS",
                "manifest_sha256":expected_manifest_sha256,"venues":out}
    except (ValueError,TypeError,KeyError,AttributeError,OverflowError,ArithmeticError):
        return blank
