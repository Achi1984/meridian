"""Offline Meridian rolling research contract, not an execution or data acquisition path.

Caller must independently authenticate frozen registrations and release/coverage receipts
against immutable Git/source evidence. No receipt is ever discovered or fabricated here.
"""
from dataclasses import dataclass, asdict
from datetime import datetime, timezone, timedelta
from hashlib import sha256
import json
import re

EFFECTIVE = datetime(2027, 1, 1, tzinfo=timezone.utc)
TERMINAL = frozenset({"PASS", "FAIL", "INSUFFICIENT_EVIDENCE", "OBSERVED_ONLY"})
SHA40 = re.compile(r"[0-9a-f]{40}")
SHA64 = re.compile(r"[0-9a-f]{64}")

def utc(value):
    if not isinstance(value, str): raise ValueError("explicit UTC timestamp required")
    t=datetime.fromisoformat(value.replace("Z","+00:00"))
    if t.tzinfo is None or t.utcoffset()!=timedelta(0):
        raise ValueError("explicit UTC timestamp required")
    return t

def month_start(t):
    return t.replace(day=1,hour=0,minute=0,second=0,microsecond=0)

def next_month(t):
    return t.replace(year=t.year+1,month=1) if t.month==12 else t.replace(month=t.month+1)

def digest(value):
    return sha256(json.dumps(asdict(value),sort_keys=True,separators=(",",":"),ensure_ascii=True).encode()).hexdigest()

def nonempty(x):
    return isinstance(x,str) and bool(x.strip())

def valid_sha(pattern,x):
    return isinstance(x,str) and pattern.fullmatch(x) is not None

@dataclass(frozen=True)
class Registration:
    candidate: str
    version: str
    scope: str
    test_start: str
    test_end: str
    training_start: str
    training_cutoff: str
    max_horizon_seconds: int
    code_commit: str
    protocol_sha256: str
    config_sha256: str
    training_manifest_sha256: str

@dataclass(frozen=True)
class FreezeReceipt:
    registration_sha256: str
    published_at: str
    receipt_ref: str

@dataclass(frozen=True)
class Protection:
    """Scope represents reviewed potential information overlap, not arbitrary labels."""
    scope: str
    start: str
    end: str
    name: str
    cleared: bool = False
    clearance_ref: str|None = None
    cleared_at: str|None = None

@dataclass(frozen=True)
class Release:
    """One completed calendar month, scope-specific. Full results retained, even failures."""
    scope: str
    start: str
    end: str
    finalized_at: str
    released_at: str
    outcome: str
    report_sha256: str
    source_manifest_sha256: str
    receipt_ref: str
    cohort_sha256: str

@dataclass(frozen=True)
class RegisteredVersion:
    registration: Registration
    receipt: FreezeReceipt
    outcome: str|None = None
    report_sha256: str|None = None
    completed_at: str|None = None

@dataclass(frozen=True)
class Exposure:
    """Append-only information-contamination receipt; never clears an observed interval."""
    scope: str
    start: str
    end: str
    observed_at: str
    receipt_ref: str

def cohort_digest(versions):
    entries=sorted((digest(v.registration),v.outcome,v.report_sha256) for v in versions)
    return sha256(json.dumps(entries,separators=(",",":"),ensure_ascii=True).encode()).hexdigest()

@dataclass(frozen=True)
class Registry:
    """Trusted, authenticated complete ledger snapshot; None must never be treated as empty.
    An empty authenticated snapshot means no 2027 development releases.
    """
    as_of: str
    protections: tuple[Protection,...]
    releases: tuple[Release,...]
    versions: tuple[RegisteredVersion,...]
    exposures: tuple[Exposure,...]
    receipt_ref: str

def frozen_candidate(name):
    if not isinstance(name,str): return True
    normalized=re.sub(r"[^A-Z0-9]","",name.upper())
    return normalized.startswith("M19183")

def _scope_overlap(left,right):
    # A trusted reviewer collapses scopes whose underlying datasets or hypotheses overlap.
    return left==right or left=="*" or right=="*"

def _overlap(a,b,c,d):
    return a<d and c<b

def _protected(p,at):
    # Clearance must already exist at the relevant historical information cutoff.
    return not p.cleared or utc(p.cleared_at)>at

def _registry_valid(registry,now):
    if not isinstance(registry,Registry) or not nonempty(registry.receipt_ref):
        return False
    if not all(isinstance(v,tuple) for v in (registry.protections,registry.releases,registry.versions,registry.exposures)):return False
    seen=set()
    try:
        # Exact trusted clock binding prevents stale ledger reuse (including omitted later exposures).
        if utc(registry.as_of)!=now:return False
        for p in registry.protections:
            if not isinstance(p,Protection) or not nonempty(p.name) or not nonempty(p.scope) or type(p.cleared) is not bool or not utc(p.start)<utc(p.end):
                return False
            if p.cleared and (not nonempty(p.clearance_ref) or not utc(p.end)<=utc(p.cleared_at)<=now):return False
            if not p.cleared and (p.clearance_ref is not None or p.cleared_at is not None):return False
        identities=set()
        for v in registry.versions:
            if not isinstance(v,RegisteredVersion) or not registration_valid(v.registration,v.receipt,registry.as_of):return False
            ident=(v.registration.candidate.strip().casefold(),v.registration.version.strip().casefold())
            if ident in identities:return False
            identities.add(ident)
            if v.outcome is None:
                if v.report_sha256 is not None or v.completed_at is not None:return False
            elif v.outcome not in TERMINAL or not valid_sha(SHA64,v.report_sha256) or not utc(v.registration.test_end)<=utc(v.completed_at)<=now:
                return False
        for e in registry.exposures:
            if not isinstance(e,Exposure) or not nonempty(e.scope) or not nonempty(e.receipt_ref) or not utc(e.start)<utc(e.end) or not utc(e.start)<=utc(e.observed_at)<=now:return False
        for r in registry.releases:
            if not isinstance(r,Release) or not nonempty(r.scope) or r.scope=="*" or not nonempty(r.receipt_ref):return False
            a,b,f,k=map(utc,(r.start,r.end,r.finalized_at,r.released_at))
            if a<EFFECTIVE or a!=month_start(a) or b!=next_month(a) or not b<=f<=k<=now:return False
            if r.outcome not in TERMINAL or not all(valid_sha(SHA64,x) for x in (r.report_sha256,r.source_manifest_sha256,r.cohort_sha256)):return False
            cohort=[v for v in registry.versions if _scope_overlap(v.registration.scope,r.scope) and _overlap(a,b,utc(v.registration.test_start),utc(v.registration.test_end))]
            if any(v.outcome is None or utc(v.completed_at)>f for v in cohort):return False
            if not cohort and r.outcome!="OBSERVED_ONLY":return False
            if r.cohort_sha256!=cohort_digest(cohort):return False
            if any(_scope_overlap(e.scope,r.scope) and _overlap(a,b,utc(e.start),utc(e.end)) for e in registry.exposures) and r.outcome!="OBSERVED_ONLY":return False
            key=(r.scope,a)
            if key in seen:return False
            seen.add(key)
            # A legacy protected cohort cannot be bypassed via a month release.
            if any(_protected(p,f) and _scope_overlap(p.scope,r.scope) and _overlap(a,b,utc(p.start),utc(p.end)) for p in registry.protections):
                return False
        return True
    except (ValueError,TypeError,AttributeError,OverflowError):
        return False

def registration_valid(reg,receipt,now):
    if not isinstance(reg,Registration) or not isinstance(receipt,FreezeReceipt):return False
    try:
        n=utc(now); a,b,z,c,p=map(utc,(reg.test_start,reg.test_end,reg.training_start,reg.training_cutoff,receipt.published_at))
        if not all(nonempty(x) for x in (reg.candidate,reg.version,reg.scope,receipt.receipt_ref)):
            return False
        if reg.scope=="*" or frozen_candidate(reg.candidate):return False
        if not (a>=EFFECTIVE and a==month_start(a) and b==month_start(b) and a<b and z<c<=p<=n and p<a):return False
        if type(reg.max_horizon_seconds) is not int or reg.max_horizon_seconds<=0:return False
        if not c+timedelta(seconds=reg.max_horizon_seconds)<=a:return False
        if not timedelta(seconds=reg.max_horizon_seconds)<b-a:return False
        if not valid_sha(SHA40,reg.code_commit) or not all(valid_sha(SHA64,x) for x in (reg.protocol_sha256,reg.config_sha256,reg.training_manifest_sha256)):return False
        return receipt.registration_sha256==digest(reg)
    except (ValueError,TypeError,AttributeError,OverflowError):return False

def _version_open(registry,reg,receipt):
    return any(v.registration==reg and v.receipt==receipt and v.outcome is None for v in registry.versions)

def _released(registry,scope,t,cutoff):
    if t<EFFECTIVE:return True
    if any(_protected(p,cutoff) and _scope_overlap(p.scope,scope) and utc(p.start)<=t<utc(p.end) for p in registry.protections):
        return False
    return any(r.scope==scope and utc(r.start)<=t<utc(r.end) and utc(r.released_at)<=cutoff for r in registry.releases)

def development_allowed(reg,receipt,registry,now,decision_at,features_known_at,outcome_at,outcome_known_at):
    """For labeled training data. All 2027 timestamps need released months by the fixed
    training cutoff. No labels crossing it, no reuse of still-protected/overlapping data.
    Historical fixed protocols are not migrated through this function.
    """
    if not registration_valid(reg,receipt,now):return False
    try:
        n=utc(now)
        if n<EFFECTIVE or not _registry_valid(registry,n) or not _version_open(registry,reg,receipt):return False
        d,k,o,ok=map(utc,(decision_at,features_known_at,outcome_at,outcome_known_at))
        cutoff=utc(reg.training_cutoff)
        if not utc(reg.training_start)<=k<=d<=o<=ok<=cutoff<=n:return False
        if o-d>timedelta(seconds=reg.max_horizon_seconds):return False
        # Every calendar month traversed by an information interval must have been released,
        # not just endpoints. No inaccessible intermediate month can be skipped.
        m=month_start(k)
        while m<=ok:
            if m>=EFFECTIVE and not _released(registry,reg.scope,m,cutoff):return False
            m=next_month(m)
        if any(_protected(p,cutoff) and _scope_overlap(p.scope,reg.scope) and
               utc(p.start)<=ok and k<utc(p.end) for p in registry.protections):
            return False
        return True
    except (ValueError,TypeError,OverflowError):return False

def evaluation_allowed(reg,receipt,registry,now,decision_at,features_known_at,outcome_at,outcome_known_at):
    """Evaluator-only access to already observable, complete rows inside frozen test.
    The trusted worker must isolate outputs until window closes; this is not ACL/sandbox.
    Released/observed data cannot receive an independent designation.
    """
    if not registration_valid(reg,receipt,now):return False
    try:
        n=utc(now)
        if n<EFFECTIVE or not _registry_valid(registry,n) or not _version_open(registry,reg,receipt):return False
        d,k,o,ok=map(utc,(decision_at,features_known_at,outcome_at,outcome_known_at))
        a,b=utc(reg.test_start),utc(reg.test_end)
        if not utc(reg.training_start)<=k<=d<=o<=ok<=n or not a<=d<=o<b:return False
        if o-d>timedelta(seconds=reg.max_horizon_seconds) or d+timedelta(seconds=reg.max_horizon_seconds)>=b:return False
        # A release at any time before evaluation means this is an observed window.
        if any(_scope_overlap(r.scope,reg.scope) and _overlap(a,b,utc(r.start),utc(r.end)) for r in registry.releases):
            return False
        # Existing legacy protections and contamination apply to test window AND inputs.
        if any(_scope_overlap(p.scope,reg.scope) and
               ((_protected(p,a) and _overlap(a,b,utc(p.start),utc(p.end))) or (_protected(p,d) and utc(p.start)<=ok and k<utc(p.end))) for p in registry.protections):return False
        if any(_scope_overlap(e.scope,reg.scope) and
               (_overlap(a,b,utc(e.start),utc(e.end)) or (utc(e.start)<=ok and k<utc(e.end))) for e in registry.exposures):return False
        return True
    except (ValueError,TypeError,OverflowError):return False
