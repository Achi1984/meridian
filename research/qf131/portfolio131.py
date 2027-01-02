"""Frozen exposure comparison. No order placement or release of capital."""
from collections import Counter
import json
from math import fsum
from pathlib import Path
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'qf121'))
from audit121 import audit, ledger, inputs, reserve, FORWARD, DAY, MIN
from availability import coverage


def first_warnings(events, positions, sizes):
    """Lock the earliest provisional observation even when its price is missing."""
    locked = set()
    for e in sorted(events, key=lambda x: x['model_seen'] or 0):
        if not e['provisional']:
            e['selection'] = 'no_warning'
            continue
        keys = [(a, start) for (a, start), p in positions.items()
                if a == e['arm'] and p['side'] == e['position_side']
                and start <= e['bar'] <= p.get('exit_bar_ms', e['bar'])]
        if len(keys) != 1:
            e['selection'] = 'unassigned'
            locked.update(keys)
            continue
        key, = keys
        e['candidate_start'] = key[1]
        if key in locked:
            e['selection'] = 'repeat'
            continue
        locked.add(key)
        if not sizes[key]:
            e['selection'] = 'no_budget'
        elif 'windows' not in e or e['position_start'] != key[1]:
            e['selection'] = 'unresolved'
        else:
            if sizes[key] != e['reserved']:
                raise ValueError('changed reservation')
            e['selection'] = 'first'


def impact(events, complete, horizon, mode):
    outcomes = Counter()
    pairs = []
    for e in events:
        if e['selection'] != 'first':
            if e['selection'] in ('unresolved', 'unassigned'):
                outcomes[e['selection']] += 1
            continue
        row = e['windows'][horizon][mode]
        outcomes[row['status']] += 1
        if row['status'] == 'paired':
            pairs.append(row)
    def subtotal(field):
        return fsum(r[field] for r in pairs) if pairs else None
    delta = subtotal('net_delta')
    return dict(outcomes=dict(outcomes), paired=len(pairs),
                paired_early=subtotal('early_net'), paired_late=subtotal('late_net'),
                paired_delta=delta, missed_profit=subtotal('missed_profit'),
                loss_avoided=subtotal('loss_avoided'),
                complete_delta=delta if complete and len(pairs)==sum(outcomes.values()) else None)


def report(trades, opens, pins, boundaries, rows, books, begin, end):
    result = audit(trades, opens, pins, boundaries, rows, books, begin, end)
    risk = reserve.compare(trades, opens)
    sizes = {(x['arm'], x['start']): x['reserved'] for x in risk['decisions']}
    positions = {(p['arm'], p['start']): p for p in trades + list(opens.values())}
    first_warnings(result['exits'], positions, sizes)
    result['budget'] = {k: risk[k] for k in ('guarded_peak','open_nominal','open_stress','remaining')}
    result['budget'].update(early_release=False, reinvestment=False)
    result['portfolio'] = {}
    result['closed_days'] = {}
    # Only use complete UTC days. Keep the extra hours for late receipts and books.
    cutoff = min(end // DAY * DAY, (end - 120*MIN) // DAY * DAY)
    for phase, lo, hi in (('technical', begin, min(FORWARD,end)),
                          ('forward', max(FORWARD,begin), end)):
        if lo >= hi:
            continue
        result['portfolio'][phase] = section(result, rows, books, phase, lo, hi)
        if lo < min(hi, cutoff):
            result['closed_days'][phase] = section(result, rows, books, phase, lo, min(hi, cutoff))
    return result


def section(result, rows, books, phase, lo, hi):
    data = coverage(rows, books, lo, hi)
    events = [e for e in result['exits'] if e['phase'] == phase and lo <= e['bar'] < hi]
    issues = Counter(e['status'] for e in events
                     if e['status'] in ('incomplete','unverified_position','conflict',
                                        'pending','unknown_clock','catchup'))
    complete = not issues and all(v['expected'] == v['observed'] for v in data.values())
    windows = {h:{m:impact(events, complete, h, m) for m in ('strict','diagnostic')}
               for h in ('journal','15m','30m','60m')}
    return dict(begin=lo, end=hi, coverage=data,
        selection=dict(Counter(e['selection'] for e in events)),
        unresolved=dict(issues), windows=windows,
        portfolio_delta=windows['journal']['strict']['complete_delta'])


if __name__ == '__main__':
    end = time.time_ns() // 1000000 // MIN * MIN
    begin = end // DAY * DAY - 2*DAY
    trades, opens, pins = ledger.snapshot()
    progress = {a: (ledger.raw(pins[a], 'wld-breakout-forward.json')['next_ms']
                      if a == 'WLD' else ledger.raw(pins[a], 'state.json')['next'])
                  for a in (pins if '--qf200' in sys.argv else opens)}
    boundaries = {a:progress[a] for a in opens}
    rows, books = inputs(begin-MIN, end) if '--archive' in sys.argv else ([], [])
    result = report(trades, opens, pins, boundaries, rows, books, begin, end)
    print(json.dumps(result, allow_nan=False, indent=2))
    if any(opt in sys.argv for opt in ('--sync141','--qf180','--qf200')):
        sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'qf141-sync'))
        from sync141 import replay
        positions = {(p['arm'],p['start']):p for p in trades + list(opens.values())}
        sync = replay(result, rows, [b for b in books if 'trigger' in b], positions)
        Path('sync141.json').write_text(json.dumps(sync, allow_nan=False, indent=2))
        if '--qf180' in sys.argv or '--qf200' in sys.argv:
            sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'qf180'))
            from consolidate import consolidate
            combined = consolidate(result, sync, positions, rows, books)
            Path('qf180.json').write_text(json.dumps(combined, allow_nan=False, indent=2))
            if '--qf200' in sys.argv:
                sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'qf181'))
                import release
                costs = release.report(trades, opens, progress, books, result, combined)
                Path('qf200.json').write_text(json.dumps(costs, allow_nan=False, indent=2))
