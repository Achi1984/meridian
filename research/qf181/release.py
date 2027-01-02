"""Fixed QF101 requests versus held reservations. No resubmission."""
from collections import Counter
from decimal import Decimal as D
from math import fsum
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / d) for d in ('qf101','qf111','qf141')]
import reserve
from pair import asset, ARMS
from quotes import SPEC, _quote
from stability import FORWARD, WEEK, monday, label


def difference(t, d):
    unit = SPEC[t['arm']][1]
    price, qty, request, held = [D(str(v)) for v in
        (t['entry'], t['qty'], d['G'], d['reserved'])]
    if not (price > 0 and qty > 0 and 0 <= held <= request):
        raise ValueError('inconsistent size')
    lot = price*unit
    wanted, reserved = int(request//lot), int(held//lot)
    missing = wanted-reserved
    result = dict(requested_contracts=wanted, held_contracts=reserved,
                  missing_contracts=missing, excluded_net=None,
                  loss_avoided=None, profit_missed=None)
    if missing and t.get('exit_known') is not None:
        net = D(str(t['net']))*missing*unit/qty
        if not net.is_finite():
            raise ValueError('invalid net')
        result.update(excluded_net=float(net), loss_avoided=float(max(0,-net)),
                      profit_missed=float(max(0,net)))
    return result


def diagnosis(case, books, begin, end):
    # Test the original blocked size in isolation. Never increase another position.
    rx, late = case['entry_known'], case['exit_known']
    if case['status'] != 'pending_same_asset' or case['held_contracts']:
        return dict(status='other_limit')
    if rx is None or case['release'] is None or case['release'] >= rx:
        return dict(status='not_cleared_before_receipt')
    if late is None:
        return dict(status='open')
    if not begin <= rx < late < end:
        return dict(status='outside_window_or_clocks')
    arm, side, n = case['arm'], case['side'], case['missing_contracts']
    a = _quote(books,arm,-side,n,rx,True)
    b = _quote(books,arm,side,n,late,True)
    result = dict(entry=a,exit=b,status='unavailable')
    if a['status']==b['status']=='quoted' and a['received'] < late and a['asof'] != b['asof']:
        result.update(status='indicative',before_funding=a['net']+b['net'])
    return result


def trace(positions, decisions, books, begin, end):
    cases = []
    locked = []
    for d in sorted(decisions,key=lambda x:(x['start'],x['arm'])):
        arm, now = d['arm'],d['start']
        t = positions[arm,now]
        locked = [p for p in locked if p['until'] is None or p['until'] >= now]
        prior = [p for p in locked if p['start'] < now]
        if d['reserved']:
            locked.append(d)
        if d['status'] not in ('pending_same_asset','budget_full','reduced'):
            continue
        same = d['status']=='pending_same_asset'
        blockers = [p for p in prior if not same or asset(p['arm'])==asset(arm)]
        if not blockers:
            raise ValueError('missing blocker')
        clocks = [p['until'] for p in blockers]
        release = None if None in clocks else max(clocks)
        case = dict(d, side=t['side'], entry_known=t['entry_known'], exit_known=t.get('exit_known'),
            phase='forward' if now>=FORWARD else 'technical', week=label(monday(now)),
            blockers=[(p['arm'],p['start'],p['until']) for p in blockers],
            release=release, last_hold_ms=None if release is None else release-now,
            **difference(t,d))
        if case['missing_contracts']:
            case['probe'] = diagnosis(case,books,begin,end)
        cases.append(case)
    # No book may be consumed twice by the diagnostic cases.
    uses = Counter()
    for c in cases:
        for leg in ('entry','exit'):
            q = c.get('probe',{}).get(leg,{})
            if 'asof' in q:
                uses[asset(c['arm']),q['asof']] += 1
    for c in cases:
        q = c.get('probe',{})
        if q.get('status')=='indicative' and any(
                uses[asset(c['arm']),q[k]['asof']]>1 for k in ('entry','exit')):
            q.pop('before_funding')
            q['status']='shared_book'
    return cases


def summary(cases):
    affected = [c for c in cases if c['missing_contracts']]
    closed = [c for c in affected if c['excluded_net'] is not None]
    partial = len(closed)!=len(affected)
    totals = None
    if closed:
        totals = {k:fsum(c[k] for c in closed) for k in ('loss_avoided','profit_missed')}
        totals['guard_minus_model'] = -fsum(c['excluded_net'] for c in closed)
    return dict(reasons=dict(Counter(c['status'] for c in cases)),
                affected=len(affected),pending=len(affected)-len(closed),
                closed_only=totals, complete_effect=None if partial or not totals else totals['guard_minus_model'])


def report(trades, opens, marks, books, audit, combined):
    if set(marks)!=set(ARMS) or audit['pins']!=combined['pins']:
        raise ValueError('journal scope')
    positions,_ = reserve.unique(trades,opens)
    decisions = reserve.compare(trades,opens)['decisions']
    cases = trace(positions,decisions,books,audit['begin'],audit['end'])
    phases = {}
    cutoff = min(audit['end'],*marks.values())
    for name in ('technical','forward'):
        subset = [c for c in cases if c['phase']==name]
        entries = [d for d in decisions if (d['start']>=FORWARD)==(name=='forward')]
        phases[name] = dict(entries=len(entries),statuses=dict(Counter(d['status'] for d in entries)),
                            **summary(subset))
    weeks = {}
    for start in range(monday(FORWARD),audit['end'],WEEK):
        group = [c for c in cases if max(FORWARD,start)<=c['start']<start+WEEK]
        stats = summary(group)
        full = start>=FORWARD and start+WEEK<=cutoff
        weeks[label(start)] = dict(journal_week_complete=full,
            eligible_effect=stats['complete_effect'] if full else None, **stats)
    forward = combined['phases'].get('forward',{})
    return dict(pins=audit['pins'], journal_progress=marks, cutoff=cutoff,
                cases=cases, phases=phases, forward_entry_weeks=weeks,
                carry_into_forward=summary([c for c in cases if c['start']<FORWARD and
                    (c['exit_known'] is None or c['exit_known']>=FORWARD)]),
                exit_window=dict(begin=max(audit['begin'],FORWARD),end=audit['end'],
                    synchronized_pairs=forward.get('accepted'),paired_only=forward.get('paired_only'),
                    portfolio_delta=forward.get('portfolio_delta')),
                combined_return=None, actual_fills=None)
