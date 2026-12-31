"""Read-only, rolling first-warning audit. No order or budget mutations."""
from collections import Counter, defaultdict
import json
import math
from pathlib import Path
import sys
import time

from opportunity import evaluate, MIN
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'qf111'))
from exits import inputs, ledger, reserve, DAY
from events import ARMS, choose, journal, reconcile
from pair import asset

FORWARD = 1798761600000


def match(p, t):
    return bool(p and (p['start'], p['side']) == (t['start'], t['side'])
                and all(math.isclose(p[k], t[k], rel_tol=1e-10) for k in ('entry', 'qty')))


def classify(e, slots, positions, boundaries, end):
    arm, side, bar = e['arm'], e['position_side'], e['bar']
    close = bar + MIN * (30 if arm == 'WLD' else 15)
    rx = e['model_seen']

    def sample(i):
        return slots.get(i, {}).get('arms', {}).get(arm, {})

    if rx is not None and not e['provisional']:
        return 'catchup'
    if e['status'] in ('unknown_clock', 'late_or_equal'):
        return e['status']
    stop = close if rx is None else rx // MIN * MIN + MIN
    if stop > end or any(not sample(i) or 'gap' in sample(i)
                         for i in range(bar, stop, MIN)):
        return 'incomplete'
    prior = sample((bar if rx is None else stop - MIN) - MIN)
    p = prior.get('position')
    t = positions.get((arm, p['start'])) if p else None
    if ('gap' in prior or not t or t['side'] != side or t['start'] > bar
            or not match(p, t) or t['entry_known'] is None
            or t['entry_known'] >= (bar if rx is None else rx)):
        return 'unverified_position'
    e.update(position_start=t['start'], clock=t['clock'])
    exit_bar = t.get('exit_bar_ms')
    if rx is None:
        if exit_bar != bar:
            return 'conflict'
        if any(not match(sample(i).get('position'), t) for i in range(bar, close, MIN)):
            return 'unverified_position'
        return 'missed_exit'
    event, = [v for v in sample(stop - MIN)['events']
              if (v['action'], v['at'], v['side']) == ('exit', bar, side)]
    e['warning_reason'] = event.get('reason', 'time' if arm != 'WLD' else None)
    if e['status'] == 'observed_before_receipt':
        if exit_bar != bar or t['exit_known'] != e['journal_seen']:
            return 'conflict'
        e.update(lead_ms=e['journal_seen'] - rx, journal_reason=t['reason'])
        return 'confirmed' if e['warning_reason'] == t['reason'] else 'reason_changed'
    if exit_bar is not None:
        return 'false_alarm' if exit_bar > bar else 'conflict'
    return 'false_alarm' if boundaries.get(arm, 0) >= close else 'pending'


def isolate(events):
    # Reusing a leg across horizons for one warning is intentional.
    users = defaultdict(set)
    pairs = []
    for i, e in enumerate(events):
        for modes in e.get('windows', {}).values():
            for mode, row in modes.items():
                keys = [(mode, asset(e['arm']), row[k]['asof'])
                        for k in ('early', 'late') if 'asof' in row[k]]
                for key in keys:
                    users[key].add(i)
                if row['status'] == 'paired':
                    pairs.append((keys, row))
    for keys, row in pairs:
        if any(len(users[key]) > 1 for key in keys):
            row.update(status='shared_book', net_delta=None, early_net=None,
                       late_net=None, late_minus_early=None, missed_profit=None,
                       loss_avoided=None)


def stats(events):
    counts = Counter(e['status'] for e in events)
    resolved = counts['confirmed'] + counts['reason_changed'] + counts['false_alarm']
    return dict(counts=dict(counts), resolved=resolved,
                false_fraction=counts['false_alarm']/resolved if resolved else None)


def audit(trades, opens, pins, boundaries, rows, books, begin, end):
    portfolio = reserve.compare(trades, opens)
    sizes = {(x['arm'], x['start']): x['reserved'] for x in portfolio['decisions']}
    positions = {(t['arm'], t['start']): t for t in trades + list(opens.values())}
    if len(positions) != len(trades) + len(opens):
        raise ValueError('duplicate position')
    slots, _ = choose(rows, begin-MIN, end)
    summary = reconcile(journal(trades, opens), rows, begin, end)
    events = []
    for v in summary['events']:
        if v['action'] != 'exit':
            continue
        e = dict(v, receipt_status=v['status'],
                 phase='forward' if v['bar'] >= FORWARD else 'technical')
        events.append(e)
        e['status'] = classify(e, slots, positions, boundaries, end)
        if e['status'] in ('confirmed', 'reason_changed', 'false_alarm'):
            key = e['arm'], e['position_start']
            e['reserved'] = sizes[key]
            e['windows'] = evaluate(books, positions[key], sizes[key], e['model_seen'], end)
    isolate(events)
    groups = {phase: {arm: stats([e for e in events if (e['phase'], e['arm']) == (phase, arm)])
                      for arm in ARMS} for phase in ('technical', 'forward')}
    paired = {mode: dict(Counter(h for e in events for h, w in e.get('windows', {}).items()
                                 if w[mode]['status'] == 'paired'))
              for mode in ('strict', 'diagnostic')}
    return dict(begin=begin, end=end, pins=pins, open_boundaries=boundaries,
                shadow_minutes=summary['observed'], missing=summary['missing'],
                arm_gaps=summary['arm_gaps'], repeated_legs=summary['repeat_events'],
                book_samples=len(books), exits=events, groups=groups, paired=paired,
                verified_return=None, actual_fills=None, funding_delta=None)


if __name__ == '__main__':
    end = time.time_ns() // 1000000 // MIN * MIN
    begin = end // DAY * DAY - 2*DAY
    trades, opens, pins = ledger.snapshot()
    boundaries = {a: (ledger.raw(pins[a], 'wld-breakout-forward.json')['next_ms']
                      if a == 'WLD' else ledger.raw(pins[a], 'state.json')['next'])
                  for a in opens}
    rows, books = inputs(begin-MIN, end) if '--archive' in sys.argv else ([], [])
    print(json.dumps(audit(trades, opens, pins, boundaries, rows, books, begin, end),
                     allow_nan=False, indent=2))
