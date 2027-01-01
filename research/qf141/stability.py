"""One QF131 replay at a time. Never concatenate overlapping snapshots."""
from collections import Counter, defaultdict
from datetime import datetime, timezone
from decimal import Decimal
import hashlib
import json
from pathlib import Path
import sys

MINUTE = 60000
DAY = 1440 * MINUTE
WEEK = 7 * DAY
FORWARD = 1798761600000
ARMS = {'ALGO-120', 'ALGO-240', 'WLD'}


def monday(ms):
    return (ms // DAY - (ms // DAY + 3) % 7) * DAY


def label(ms):
    return datetime.fromtimestamp(ms / 1000, timezone.utc).date().isoformat()


def number(x):
    if type(x) not in (int, float, Decimal) or not Decimal(str(x)).is_finite():
        raise ValueError('invalid USDT')
    return Decimal(str(x))


def sign(x):
    return (x > 0) - (x < 0)


def stability(weeks):
    if len(weeks) < 2 or None in weeks.values():
        return None
    values = {k: number(v) for k, v in weeks.items()}
    total = sum(values.values())
    gross = sum(map(abs, values.values()))
    omitted = {k: total - v for k, v in values.items()}
    return dict(without_week={k: float(v) for k, v in omitted.items()},
                sign_preserved=all(sign(v) == sign(total) for v in omitted.values()),
                largest_absolute_share=float(max(map(abs, values.values())) / gross)
                if gross else None)


def section(data, events, phase):
    lo, hi = data['begin'], data['end']
    if not (lo < hi and lo % MINUTE == hi % MINUTE == 0 and
            ((phase == 'technical' and hi <= FORWARD) or
             (phase == 'forward' and lo >= FORWARD))):
        raise ValueError('phase bounds')
    coverage = data['coverage']
    if set(coverage) != ARMS:
        raise ValueError('arm set')
    expected = (hi - lo) // MINUTE
    gaps = {}
    for arm, c in coverage.items():
        if c['expected'] != expected or not 0 <= c['observed'] <= expected:
            raise ValueError('minute count')
        gaps[arm] = expected - c['observed']
    rows = [e for e in events if lo <= e['bar'] < hi]
    if Counter(e['selection'] for e in rows) != data['selection']:
        raise ValueError('selection mismatch')
    values = defaultdict(list)
    failures = Counter()
    for e in rows:
        kind = e['selection']
        if kind in ('unresolved', 'unassigned'):
            failures[kind] += 1
        if kind != 'first':
            continue
        r = e['windows']['journal']['strict']
        if r['status'] != 'paired':
            failures[r['status']] += 1
            continue
        values[monday(e['bar'])].append(number(r['net_delta']))
    pairs = [v for group in values.values() for v in group]
    strict = data['windows']['journal']['strict']
    if strict['paired'] != len(pairs) or Counter(strict['outcomes']) != failures + Counter(paired=len(pairs)):
        raise ValueError('strict outcome mismatch')
    complete = bool(pairs and not failures and not data['unresolved']
                    and not any(gaps.values()) and data['portfolio_delta'] is not None
                    and strict['complete_delta'] is not None)
    if complete:
        for reference in (data['portfolio_delta'], strict['complete_delta']):
            if abs(number(reference) - sum(pairs)) > Decimal('0.00000001'):
                raise ValueError('portfolio mismatch')
    weeks = {}
    for start in range(monday(lo), hi, WEEK):
        group = values.get(start, [])
        full = lo <= start and start + WEEK <= hi
        weeks[label(start)] = dict(full=full, pairs=len(group),
            paired_delta=float(sum(group)) if group else None,
            positive=sum(v > 0 for v in group), negative=sum(v < 0 for v in group),
            neutral=group.count(0))
    # No evidence from a week without pairs. Partial edge weeks are descriptive.
    eligible = {label(k): sum(v) for k, v in values.items() if weeks[label(k)]['full']}
    full_count = sum(w['full'] for w in weeks.values())
    return dict(begin=lo, end=hi, missing_minutes=gaps, selection=data['selection'],
                unresolved=data['unresolved'], failures=dict(failures), pairs=len(pairs),
                portfolio_delta=float(sum(pairs)) if complete else None, weeks=weeks,
                stability=stability(eligible) if complete and len(eligible) == full_count else None)


def report(a):
    locked = set()
    for e in sorted(a['exits'], key=lambda e: e['model_seen'] or 0):
        if e['phase'] != ('technical' if e['bar'] < FORWARD else 'forward') or e['arm'] not in ARMS:
            raise ValueError('event phase or arm')
        kind = e['selection']
        if kind in ('no_warning', 'unassigned'):
            continue
        key = e['arm'], e['candidate_start']
        if kind in ('first', 'unresolved', 'no_budget'):
            if key in locked or not e['provisional']:
                raise ValueError('invalid first warning')
            locked.add(key)
        elif kind == 'repeat':
            locked.add(key)  # QF131 also locks ambiguous candidates
        else:
            raise ValueError('unknown selection')
    return {scope: {p: section(s, a['exits'], p) for p, s in a[scope].items()}
            for scope in ('portfolio', 'closed_days')}


if __name__ == '__main__':
    if len(sys.argv) != 2:
        sys.exit('usage: python3 stability.py audit.json')
    raw = Path(sys.argv[1]).read_bytes()
    print(json.dumps(dict(source_sha256=hashlib.sha256(raw).hexdigest(),
                          **report(json.loads(raw, parse_float=Decimal))),
                     indent=2, allow_nan=False, sort_keys=True))
