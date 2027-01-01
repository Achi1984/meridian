"""Frozen QF111 first-book rules on identical observation minutes."""
from collections import Counter, defaultdict
from math import ceil, isfinite
from pathlib import Path
import json
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'qf151'))
from gaps import ARMS, MIN, checked, choose, classify, collect, runs
from quotes import _quote, compare_quotes


def latency(values):
    if not values:
        return None
    data = sorted(values)
    return dict(p50=data[ceil(len(data)*.5)-1], p95=data[ceil(len(data)*.95)-1],
                maximum=data[-1])


def probe(books, arm, rx):
    bid, ask = [_quote(books, arm, side, 1, rx, True) for side in (1, -1)]
    if bid['status'] != ask['status']:
        return 'one_sided', None
    return bid['status'], bid.get('delay_ms')


def monitor(rows, books, lo, hi, supplemental):
    if lo >= hi or lo % MIN or hi % MIN:
        raise ValueError('range')
    selected, duplicates = choose(rows, lo, hi)
    baseline, all_books = defaultdict(list), defaultdict(list)
    for book in books:
        t = book['ms']
        if book['source'] in supplemental:
            if book.get('trigger') != t:
                raise ValueError('trigger mismatch')
        else:
            if 'trigger' in book:
                raise ValueError('unknown source')
            baseline[t].append(book)
        all_books[t].append(book)
    arms = {}
    joint = [True]*((hi-lo)//MIN)
    for arm in ARMS:
        gaps = []
        models, before, after, transition = Counter(), Counter(), Counter(), Counter()
        delays, covered, triggers, bad_slots = [], [], [], []
        for t in range(lo, hi, MIN):
            row = selected.get(t)
            state = classify(row, arm)
            models[state] += 1
            if state != 'observed':
                if state != 'absent':
                    gaps.append(dict(ms=t, reason=str(row['arms'][arm].get('gap',state))[:120]))
                covered.append(False)
                continue
            rx = row['arms'][arm]['received']
            own = [b for b in all_books[t] if b.get('trigger') == t and b['source'] == row['source']]
            triggers.append(bool(own))
            a, _ = probe(baseline[t], arm, rx)
            b, delay = probe(all_books[t], arm, rx)
            before[a] += 1
            after[b] += 1
            transition[a+' -> '+b] += 1
            covered.append(b == 'quoted')
            if b == 'quoted':
                delays.append(delay)
            else:
                bad_slots.append(t)
        joint = [x and y for x,y in zip(joint,covered)]
        arms[arm] = dict(models=dict(models), gap_details=gaps, own_trigger_minutes=sum(triggers),
                         missing_own_trigger=len(triggers)-sum(triggers),
                         regular=dict(before), combined=dict(after), changes=dict(transition),
                         latency_ms=latency(delays), combined_coverage=runs(covered),
                         first_unquoted=bad_slots[0] if bad_slots else None,
                         last_unquoted=bad_slots[-1] if bad_slots else None)
    return dict(begin=lo, end=hi, expected=(hi-lo)//MIN, duplicates=duplicates, arms=arms, joint=runs(joint))


def full_size(audit, books):
    results = []
    for e in audit['exits']:
        if e['selection'] != 'first':
            continue
        strict = e['windows']['journal']['strict']
        n = strict['early'].get('contracts')
        if (type(n) is not int or n <= 0 or n != strict['late'].get('contracts')
                or type(e.get('reserved')) not in (int,float)
                or not isfinite(e['reserved']) or e['reserved'] <= 0
                or e['status'] not in ('confirmed','reason_changed')
                or type(e.get('journal_seen')) is not int
                or not audit['begin'] <= e['model_seen'] < e['journal_seen'] < audit['end']):
            results.append(dict(arm=e['arm'], status='not_replayable'))
            continue
        pair = compare_quotes(books, e['arm'], e['position_side'], n,
                              e['model_seen'], e['journal_seen'])['strict']
        if pair != {k:strict[k] for k in pair}:
            raise ValueError('QF131 replay mismatch')
        results.append(dict(arm=e['arm'], contracts=n, status=pair['status'],
                            early=pair['early']['status'], late=pair['late']['status']))
    return results


def run(folder, pins, audit=None, window=None):
    if len({name.split('-',1)[1] for name in pins}) != len(pins):
        raise ValueError('ambiguous run')
    sources = {name[5:-4] for name in pins if name.startswith('qf81-')}
    if audit is not None:
        lo, hi = audit['begin'], audit['end']
    else:
        lo, hi = window
        if any(type(x) is not int for x in window) or lo < 0 or hi <= lo:
            raise ValueError("invalid timestamps")
    rows, books = collect(folder, pins, lo, hi)
    result = monitor(rows, books, lo, hi, sources)
    if audit is not None:
        result['reserved_exits'] = full_size(audit, books)
        for arm, data in result['arms'].items():
            ref = audit['portfolio']['technical']['coverage'][arm]
            if (data['combined'].get('quoted',0) != ref['strict']['two_sided']
                    or data['models'].get('observed',0) != ref['observed']):
                raise ValueError('QF131 coverage mismatch')
    return result


if __name__ == '__main__':
    source, folder, manifest = map(Path, sys.argv[1:])
    pins = json.loads(manifest.read_text())
    if pins['original'].keys() & pins['extension'].keys():
        raise ValueError('reused archive')
    checked(source, pins['audit'])
    data = dict(original=run(folder,pins['original'],json.loads(source.read_text())),
                extension=run(folder,pins['extension'],window=pins['window']))
    print(json.dumps(data, sort_keys=True, indent=2, allow_nan=False))
