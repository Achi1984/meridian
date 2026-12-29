"""Synthetic RF16–17 tests only; no real source rows or 2027 data."""
from dataclasses import asdict
import hashlib
import json
from datetime import datetime, timedelta, timezone
import unittest
from source_audit import (Candidate, create_receipt, manifest_digest, audit_events,
                          audit_funding_oi, audit_event_dataset, _cluster_count, PASS, KILL, UNAVAILABLE)

SRC=hashlib.sha256(b"synthetic example bytes only").hexdigest()
BYTES={SRC:b"synthetic example bytes only"}
C=Candidate("synthetic:token","evt-001","OKX","SYN-USDT-SWAP")
ASSET={"asset_id":C.asset_id,"token_unit":"SYN"}
EV={**ASSET,"event_id":C.event_id}
INST={**ASSET,"venue":C.venue,"instrument":C.instrument,"contract_id":"SYNTHETIC-CONTRACT-1"}
HOURS=[f"2026-06-01T{h:02d}:00:00Z" for h in (9,10,11)]
D="2026-06-01T12:00:00Z"
RELEASE=D

def prev_time(t,h):
    return (datetime.fromisoformat(t.replace("Z","+00:00"))-timedelta(hours=h)).isoformat().replace("+00:00","Z")

def receipt(kind,p,t):
    return create_receipt(kind=kind,event_at=t,published_at=t,known_at=t,
                          source_uri="https://example.invalid/synthetic",source_sha256=SRC,
                          locator=kind+":"+t,payload=p)

def event_fixture():
    e=receipt("EVENT",{**EV,"revision":1,"supersedes":None,"status":"SCHEDULED","unlock_tokens":6,"release_at":RELEASE},HOURS[0])
    rows=[e]
    for t in HOURS:
        w={"window_start":prev_time(t,24),"window_end":t}
        rows.extend([
          receipt("EVENT_COVERAGE",{**EV,"complete":True,"complete_through":t,"latest_revision":1,"head_receipt_sha256":e.receipt_sha256},t),
          receipt("SUPPLY",{**ASSET,"supply_basis":"CIRCULATING","archive_vintage_at":t,"circulating_tokens":100,"market_cap":30,"fdv":300},t),
          receipt("IDENTITY",{**INST,"status":"TRADING","instrument_type":"LINEAR_PERP","quote":"USDT","listed_at":"2020-12-01T00:00:00Z","delisting_at":"2026-08-01T00:00:00Z"},t),
          receipt("MARKET",{**INST,**w,"mark_price":1,"quote":"USDT","coin_24h":-.04,"btc_24h":.01,"eth_24h":.02,"peers_24h":.01,"peer_assets":["synthetic:peer"],"historically_eligible_peers":True},t),
          receipt("FUNDING",{**INST,"rate":.001,"rate_unit":"FRACTION","actual_settlement":True,"latest_confirmed":True,"settlement_at":"2026-06-01T08:00:00Z"},t),
          receipt("OI",{**INST,**w,"start_oi":100,"end_oi":120,"oi_unit":"CONTRACT","start_oi_unit":"CONTRACT","end_oi_unit":"CONTRACT"},t),
        ])
    actual={**EV,"event_at":RELEASE,"published_at":RELEASE,"known_at":"2026-06-01T12:30:00Z",
            "source_sha256":SRC,"locator":"synthetic-actual","status":"RELEASED","actual_tokens":2,
            "evidence_kind":"MAPPED_FINALIZED_VESTING_EVENT","complete":True}
    return rows,actual

def ev_pin(rows,actual,hours=HOURS,source_bytes=BYTES):
    actual_sha=hashlib.sha256(json.dumps(actual,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode("ascii")).hexdigest() if actual is not None else None
    return manifest_digest(payload={"kind":"EVENT_LEDGER","candidate":asdict(C),"receipt_sha256":sorted(r.receipt_sha256 for r in rows),"decision_hours":list(hours),"actual_sha256":actual_sha},source_bytes=source_bytes)

def run_event(rows,actual,hours=HOURS,source_bytes=BYTES, pin=None, **kw):
    return audit_events(candidate=C,receipts=rows,decision_hours=hours,actual=actual,source_bytes=source_bytes,
                        expected_manifest_sha256=pin or ev_pin(rows,actual,hours,source_bytes),synthetic_only=kw.get("synthetic_only",True))

def mutate(rows,kind,t,**props):
    out=[]
    for r in rows:
        if r.kind==kind and r.known_at==t:
            p=json.loads(r.payload_json);p.update(props);out.append(receipt(kind,p,t))
        else: out.append(r)
    return out

def funding_fixture():
    def row(t,**props):
        return {**INST,"event_at":t,"published_at":t,"known_at":t,"source_sha256":SRC,"locator":"synthetic:"+t,**props}
    ident=row(D,instrument_type="LINEAR_PERP",quote="USDT",status="TRADING",listed_at="2020-01-01T00:00:00Z",delisting_at=None)
    s0="2026-06-01T00:00:00Z";s1="2026-06-01T08:00:00Z";s2="2026-06-01T11:00:00Z"
    sched=row(D,complete=True,previous_settlement_at=s0,next_expected_at="2026-06-01T14:00:00Z",expected_settlements=[s1,s2])
    settlements=[row(s1,settlement_at=s1,interval_start_at=s0,rate_kind="REALIZED",rate_unit="FRACTION",rate=.0001),
                 row(s2,settlement_at=s2,interval_start_at=s1,rate_kind="REALIZED",rate_unit="FRACTION",rate=-.0002)]
    endpoints=[row(prev_time(D,24),oi=100,oi_unit="CONTRACT"),row(D,oi=125,oi_unit="CONTRACT")]
    return ident,sched,settlements,endpoints

def run_funding(identity,schedule,settlements,oi_endpoints,decision_at=D,source_bytes=BYTES,pin=None,synthetic_only=True):
    payload=dict(kind="FUNDING_OI_COVERAGE",identity=identity,schedule=schedule,settlements=settlements,oi_endpoints=oi_endpoints,decision_at=decision_at)
    return audit_funding_oi(identity=identity,schedule=schedule,settlements=settlements,oi_endpoints=oi_endpoints,decision_at=decision_at,source_bytes=source_bytes,expected_manifest_sha256=pin or manifest_digest(payload=payload,source_bytes=source_bytes),synthetic_only=synthetic_only)

class EventLedgerTests(unittest.TestCase):
    def test_first_eligible_kept_actual_differs(self):
        rows,actual=event_fixture(); r=run_event(rows,actual)
        self.assertEqual(r["verdict"],PASS); self.assertEqual(r["decision_count"],3)
        for s in r["strategies"].values():
            self.assertEqual(s["first"]["decision_at"],HOURS[0]); self.assertEqual(s["first"]["planned_unlock_tokens"],6)
            self.assertEqual(s["actual_unlock_tokens"],2); self.assertEqual(s["counts"][PASS],3)
        self.assertFalse(r["historical_admission"]);self.assertFalse(r["execution_authorized"]);self.assertFalse(r["actual_pnl_available"])
    def test_missing_early_coverage_never_backfills(self):
        rows,a=event_fixture();rows=[r for r in rows if not (r.kind=="EVENT_COVERAGE" and r.known_at==HOURS[0])]
        x=run_event(rows,a);self.assertEqual(x["verdict"],UNAVAILABLE);self.assertIsNone(x["strategies"]["RF01"]["first"])
        self.assertEqual(x["strategies"]["RF01"]["counts"][PASS],2)
    def test_frozen_roster_missing_earlier_hour(self):
        rows,a=event_fixture();self.assertEqual(run_event(rows,a,HOURS[1:])["reason"],"HOURLY_ROSTER_MISMATCH")
    def test_later_revision_not_backfilled(self):
        rows,a=event_fixture();e2=receipt("EVENT",{**EV,"revision":2,"supersedes":rows[0].receipt_sha256,"status":"SCHEDULED","unlock_tokens":2,"release_at":RELEASE},HOURS[1]);rows.append(e2)
        for t in HOURS[1:]:rows=mutate(rows,"EVENT_COVERAGE",t,latest_revision=2,head_receipt_sha256=e2.receipt_sha256)
        x=run_event(rows,a)["strategies"]["RF01"];self.assertEqual(x["first"]["planned_unlock_tokens"],6);self.assertEqual(x["counts"][KILL],2)
    def test_actual_missing_or_cancelled_never_removes_prior_signal(self):
        rows,a=event_fixture();x=run_event(rows,None);self.assertEqual(x["verdict"],UNAVAILABLE);self.assertEqual(x["strategies"]["RF01"]["selection_verdict"],PASS)
        a.update(status="CANCELLED",actual_tokens=0);x=run_event(rows,a);self.assertEqual(x["strategies"]["RF01"]["first"]["decision_at"],HOURS[0]);self.assertEqual(x["strategies"]["RF01"]["actual_status"],"CANCELLED")
    def test_supply_vintage_and_unit_mismatch(self):
        rows,a=event_fixture();x=run_event(mutate(rows,"SUPPLY",HOURS[0],supply_basis="TOTAL"),a);self.assertIsNone(x["strategies"]["RF01"]["first"])
        x=run_event(mutate(rows,"OI",HOURS[0],end_oi_unit="USD_VALUE"),a);self.assertIsNone(x["strategies"]["RF02"]["first"]);self.assertIsNotNone(x["strategies"]["RF05"]["first"])
    def test_rf02_funding_before_listing_unavailable(self):
        rows,a=event_fixture()
        rows=mutate(rows,"IDENTITY",HOURS[0],listed_at="2026-05-31T08:30:00Z")
        rows=mutate(rows,"FUNDING",HOURS[0],settlement_at="2026-05-30T08:00:00Z")
        x=run_event(rows,a)["strategies"]
        self.assertIsNone(x["RF02"]["first"])
        self.assertEqual(x["RF02"]["selection_verdict"],UNAVAILABLE)
        self.assertEqual(x["RF01"]["first"]["decision_at"],HOURS[0])
        self.assertEqual(x["RF05"]["first"]["decision_at"],HOURS[0])
    def test_rf02_lagged_oi_window_before_listing_unavailable(self):
        rows,a=event_fixture()
        rows=mutate(rows,"IDENTITY",HOURS[0],listed_at="2026-05-31T08:30:00Z")
        rows=[r for r in rows if not (r.kind=="OI" and r.known_at==HOURS[0])]
        oi_t="2026-06-01T08:00:00Z"
        rows.append(receipt("OI",{**INST,"window_start":prev_time(oi_t,24),"window_end":oi_t,
                     "start_oi":100,"end_oi":120,"oi_unit":"CONTRACT","start_oi_unit":"CONTRACT","end_oi_unit":"CONTRACT"},oi_t))
        x=run_event(rows,a)["strategies"]
        self.assertEqual(x["RF02"]["selection_verdict"],UNAVAILABLE)
        self.assertIsNone(x["RF02"]["first"])
        self.assertEqual(x["RF05"]["first"]["decision_at"],HOURS[0])
    def test_contract_migration_in_event_ledger_fails_closed(self):
        rows,a=event_fixture()
        for k in ("IDENTITY","MARKET","FUNDING","OI"):
            rows=mutate(rows,k,HOURS[1],contract_id="SYNTHETIC-CONTRACT-2")
        x=run_event(rows,a)
        self.assertEqual(x["verdict"],UNAVAILABLE);self.assertEqual(x["reason"],"CONTRACT_ID_CHANGED")
        self.assertEqual(x["strategies"],{})
    def test_manifest_and_byte_mismatch(self):
        rows,a=event_fixture();pin=ev_pin(rows,a);a["actual_tokens"]=9
        self.assertEqual(run_event(rows,a,pin=pin)["verdict"],UNAVAILABLE)
        self.assertEqual(run_event(rows,a,pin=pin,source_bytes={SRC:b"changed"})["verdict"],UNAVAILABLE)
        self.assertEqual(run_event(rows,a,synthetic_only=False)["verdict"],UNAVAILABLE)
    def test_2027_cutoff_never_admits_actual_or_terminal(self):
        rows,a=event_fixture();a["known_at"]="2027-01-01T00:00:00Z";self.assertEqual(run_event(rows,a)["verdict"],UNAVAILABLE)
        self.assertEqual(run_event(rows,None,["2026-12-31T12:00:00Z"])["verdict"],UNAVAILABLE)

class FundingCoverageTests(unittest.TestCase):
    def test_exact_variable_intervals(self):
        r=run_funding(*funding_fixture());self.assertEqual(r["verdict"],PASS);self.assertEqual([x["interval_seconds"] for x in r["realized_intervals"]],[28800,10800]);self.assertFalse(r["execution_authorized"])
    def test_gap_duplicate_or_invalid_schedule(self):
        i,s,f,o=funding_fixture();self.assertEqual(run_funding(i,s,f[:1],o)["reason"],"SETTLEMENT_ROSTER_MISMATCH")
        self.assertEqual(run_funding(i,s,[f[0],f[0]],o)["verdict"],UNAVAILABLE)
        s["complete"]=False;self.assertEqual(run_funding(i,s,f,o)["verdict"],UNAVAILABLE)
    def test_predicted_percentage_and_interval_mismatch(self):
        for key,v in (("rate_kind","PREDICTED"),("rate_unit","PERCENT"),("interval_start_at","2026-06-01T02:00:00Z")):
            i,s,f,o=funding_fixture();f[0][key]=v;self.assertEqual(run_funding(i,s,f,o)["verdict"],UNAVAILABLE)
    def test_oi_units_scope_timestamp(self):
        for key,v in (("oi_unit","USD_VALUE"),("instrument","OTHER"),("event_at","2026-05-31T11:00:00Z"),("known_at","2026-06-01T13:00:00Z")):
            i,s,f,o=funding_fixture();o[0][key]=v;self.assertEqual(run_funding(i,s,f,o)["verdict"],UNAVAILABLE)
    def test_listing_and_terminal(self):
        i,s,f,o=funding_fixture();i["listed_at"]="2026-06-01T09:00:00Z";self.assertEqual(run_funding(i,s,f,o)["verdict"],UNAVAILABLE)
        i,s,f,o=funding_fixture();self.assertEqual(run_funding(i,s,f,o,"2026-12-30T23:00:00Z")["verdict"],UNAVAILABLE)
    def test_non_synthetic_denied(self):
        self.assertEqual(run_funding(*funding_fixture(),synthetic_only=False)["verdict"],UNAVAILABLE)

class DatasetTests(unittest.TestCase):
    def test_dataset_small_sample_not_admitted(self):
        rows,a=event_fixture();p=ev_pin(rows,a);b=dict(candidate=C,receipts=rows,decision_hours=HOURS,actual=a,expected_manifest_sha256=p)
        pin=manifest_digest(payload=dict(kind="EVENT_DATASET",roster=[asdict(C)],bundle_manifest_sha256=[p]),source_bytes=BYTES)
        r=audit_event_dataset(bundles=[b],roster=[C],source_bytes=BYTES,expected_manifest_sha256=pin,synthetic_only=True)
        self.assertEqual(r["verdict"],"INSUFFICIENT_EVIDENCE");self.assertFalse(r["historical_admission"])
        self.assertEqual(r["venues"]["OKX"]["RF01"]["independent_fixture_clusters"],1)
        self.assertEqual(r["venues"]["OKX"]["RF01"]["decision_years"],[2026])
        c2=Candidate(C.asset_id,C.event_id,C.venue,"SYN2-USDT-SWAP")
        self.assertEqual(audit_event_dataset(bundles=[b,b],roster=[C,c2],source_bytes=BYTES,expected_manifest_sha256=pin,synthetic_only=True)["reason"],"INVALID_OR_MISSING")
    def test_transitive_asset_and_release_week_overlap(self):
        def e(x):return {"planned_release_at":x,"decision_at":prev_time(x,25)}
        events=[("a",e("2026-06-01T12:00:00Z")),("a",e("2026-07-06T12:00:00Z")),("b",e("2026-07-07T12:00:00Z")),("c",e("2026-08-03T12:00:00Z"))]
        self.assertEqual(_cluster_count(events),2)
    def test_cross_week_holding_overlap_is_one_cluster(self):
        a=("a",{"planned_release_at":"2026-06-07T23:00:00Z","decision_at":"2026-06-07T12:00:00Z"})
        b=("b",{"planned_release_at":"2026-06-08T23:00:00Z","decision_at":"2026-06-08T00:00:00Z"})
        self.assertEqual(_cluster_count([a,b]),1)
        b[1]["decision_at"]="2026-06-08T12:00:00Z"
        self.assertEqual(_cluster_count([a,b]),2)  # exact touch, no overlap

if __name__ == "__main__": unittest.main()
