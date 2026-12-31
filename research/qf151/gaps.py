"""Read-only cross-check of one QF131 window against pinned source archives."""
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import re
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / d) for d in ('qf141', 'qf131')]
from stability import report, monday, label, WEEK
from availability import coverage, choose, ARMS, MIN
from quotes import SPEC


def checked(path, expected):
    if hashlib.sha256(path.read_bytes()).hexdigest() != expected:
        raise ValueError(f'digest mismatch: {path.name}')


def collect(folder, pins, lo, hi):
    rows, books = [], []
    for name, digest in sorted(pins.items()):
        match = re.fullmatch(r'(qf71|qf81)-(\d+-1)\.zip', name)
        if not match:
            raise ValueError('not a first attempt')
        job, source = match.groups()
        path = folder / name
        checked(path, digest)
        with zipfile.ZipFile(path) as z:
            files = [('samples.jsonl', books)] if job == 'qf71' else [('shadow.jsonl', rows)]
            if job == 'qf81' and 'exit-books.jsonl' in z.namelist():
                files.append(('exit-books.jsonl', books))
            for member, target in files:
                if z.namelist().count(member) != 1 or z.getinfo(member).file_size > 8*1024**2:
                    raise ValueError('ambiguous or oversized archive')
                for line in z.open(member):
                    r = json.loads(line)
                    if r['source'] != source or type(r['ms']) is not int or r['ms'] % MIN:
                        raise ValueError('source or clock')
                    if lo <= r['ms'] < hi:
                        target.append(r)
    return rows, books


def classify(row, arm):
    if row is None:
        return 'absent'
    a = row['arms'][arm]
    if 'gap' in a:
        return 'explicit'
    rx, mark, t = a.get('received'), a.get('mark_ms'), row['ms']
    if (type(rx) is not int or type(mark) is not int or
            not row['start'] <= rx < t + MIN or not t <= mark <= rx):
        return 'bad_clock'
    return 'observed'


def runs(states):
    gaps = []
    for i, good in enumerate(states):
        if not good:
            if gaps and gaps[-1][1] == i:
                gaps[-1][1] += 1
            else:
                gaps.append([i, i+1])
    n = len(states)
    left = gaps[0][1] if gaps and gaps[0][0] == 0 else 0
    right = n-gaps[-1][0] if gaps and gaps[-1][1] == n and left != n else 0
    return dict(observed=sum(states), leading=left, trailing=right,
                internal=n-sum(states)-left-right, series=len(gaps),
                longest=max((b-a for a,b in gaps), default=0))


def book_timing(selected, books):
    """Timing is necessary, never sufficient for executable depth."""
    by_slot = defaultdict(list)
    for book in books:
        by_slot[book['ms']].append(book)
    counts = {arm: Counter() for arm in ARMS}
    for t, row in selected.items():
        for arm in ARMS:
            if classify(row, arm) != 'observed':
                continue
            rx = row['arms'][arm]['received']
            key = SPEC[arm][0] + ':book'
            stamps = [item['obs'][key].get('request') for item in by_slot[t]
                      if item['obs'].get(key) is not None]
            if not stamps:
                status = 'absent'
            elif any(type(x) is not int or not t <= x < t+MIN for x in stamps):
                status = 'invalid'
            elif max(stamps) <= rx:
                status = 'only_before_or_at_receipt'
            else:
                status = 'after_receipt'
            counts[arm][status] += 1
    return {arm: dict(v) for arm, v in counts.items()}


def grid(rows, books, lo, hi):
    if lo >= hi or lo % MIN or hi % MIN:
        raise ValueError('invalid range')
    selected, duplicates = choose(rows, lo, hi)
    slots = range(lo, hi, MIN)
    states = {a: [classify(selected.get(t), a) for t in slots] for a in ARMS}
    arms = {a: dict(counts=dict(Counter(v)), **runs([x == 'observed' for x in v]))
            for a, v in states.items()}
    common = [all(states[a][i] == 'observed' for a in ARMS) for i in range(len(slots))]
    result = dict(expected=len(slots), arms=arms, duplicates=duplicates, common=runs(common),
                  book_requests=book_timing(selected, books))
    if any('bad_clock' in v for v in states.values()):
        result['coverage'] = None
    else:
        result['coverage'] = coverage(rows, books, lo, hi)
    return result, common


def weeks(lo, hi, common, phase, matched, events=()):
    result = {}
    for start in range(monday(lo), hi, WEEK):
        left, right = max(lo, start), min(hi, start+WEEK)
        stats = runs(common[(left-lo)//MIN:(right-lo)//MIN])
        failures = Counter()
        for event in events:
            if not left <= event['bar'] < right:
                continue
            kind = event['selection']
            if kind in ('unresolved', 'unassigned'):
                failures[kind] += 1
            if kind == 'first':
                status = event['windows']['journal']['strict']['status']
                if status != 'paired':
                    failures[status] += 1
        reasons = []
        if failures:
            reasons.append('strict_pair_failure')
        if right-left != WEEK:
            reasons.append('partial')
        if stats['series']:
            reasons.append('missing_minutes')
        if not matched:
            reasons.append('coverage_mismatch')
        if not phase['weeks'][label(start)]['pairs']:
            reasons.append('no_strict_pairs')
        if phase['portfolio_delta'] is None:
            reasons.append('incomplete_portfolio')
        result[label(start)] = dict(**stats, blocked=reasons, failures=dict(failures))
    return result


def diagnose(audit, original, later):
    summary = report(audit)['portfolio']
    out = {}
    for key, phase in summary.items():
        lo, hi = phase['begin'], phase['end']
        base, common = grid(*original, lo, hi)
        matched = base['coverage'] == audit['portfolio'][key]['coverage']
        current, updated = grid(original[0]+later[0], original[1]+later[1], lo, hi)
        by_week = weeks(lo, hi, common, phase, matched, audit['exits'])
        out[key] = dict(begin=lo, end=hi, original=base, matches_qf131=matched,
                        strict_pairs=phase['pairs'], failures=phase['failures'],
                        weeks=by_week, stability=phase['stability'] if matched else None,
                        later_diagnostic=dict(common=current['common'],
                            newly_observed=sum(y and not x for x,y in zip(common, updated)),
                            lost=sum(x and not y for x,y in zip(common, updated))))
    return out


if __name__ == '__main__':
    audit_path, folder, manifest = map(Path, sys.argv[1:])
    pins = json.loads(manifest.read_text())
    checked(audit_path, pins['audit'])
    audit = json.loads(audit_path.read_text())
    if pins['original'].keys() & pins['later'].keys():
        raise ValueError('archive counted twice')
    inputs = [collect(folder, pins[k], audit['begin'], audit['end']) for k in ('original','later')]
    print(json.dumps(diagnose(audit, *inputs), indent=2, sort_keys=True, allow_nan=False))
