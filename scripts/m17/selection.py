"""M17.01/02: offline screening. Missing evidence never grants admission."""
from datetime import date
from math import isfinite

from risk import Gate
from walk import _month


def number(x):
    return type(x) in (float, int) and isfinite(x)


def evaluate(version, windows, evidence):
    if not isinstance(version, str) or not version.strip() or version != version.strip():
        raise ValueError('version')
    reasons = []
    margins, losses, calendar = [], [], []
    for w in windows:
        if w.get('policy_version') != version:
            reasons.append('window_version')
        if calendar and calendar[0][2] != w['benchmark_id']:
            raise ValueError('benchmark changed')
        start, end = map(date.fromisoformat, (w['start'], w['end']))
        if (start.day != 1 or end != _month(start, 6) or end > date(2027, 1, 1)
                or (calendar and calendar[-1][1] != start)
                or w['days'] != (end-start).days or not w['benchmark_id']):
            raise ValueError('incomplete test window')
        calendar.append((start, end, w['benchmark_id']))
        net, bench, dd, bdd = [w[k] for k in ('net','benchmark','dd','benchmark_dd')]
        if not (all(map(number, (net, bench, dd, bdd))) and min(net, bench) > -1
                and 0 <= dd < 1 and 0 <= bdd < 1):
            raise ValueError('invalid performance')
        margins.append(net-bench)
        losses.append(dd)
        if net <= 0:
            reasons.append('net')
        if net <= bench:
            reasons.append('benchmark')
        if dd >= bdd:
            reasons.append('drawdown')
    if not calendar:
        reasons.append('no_windows')
    elif (evidence.get('start'), evidence.get('end'), evidence.get('benchmark_id')) != (
            windows[0]['start'], windows[-1]['end'], windows[0]['benchmark_id']):
        reasons.append('scope')
    if evidence.get('version') != version:
        reasons.append('version')
    for flag in ('untouched', 'independent_review', 'paper_matched', 'costs_verified'):
        if evidence.get(flag) is not True:
            reasons.append(flag)
    for key, test in [('stress', lambda x: x > 0), ('ex_top', lambda x: x > 0),
                      ('t', lambda x: x > 3), ('holm', lambda x: 0 <= x < .05),
                      ('dsr', lambda x: .95 < x <= 1)]:
        value = evidence.get(key)
        if not number(value) or not test(value):
            reasons.append(key)
    return dict(version=version, calendar=calendar, reasons=sorted(set(reasons)),
                worst_excess=min(margins, default=None), max_dd=max(losses, default=None))


def screen(candidates):
    """One precommitted comparison universe. Check calendar and benchmark path."""
    results = []
    reference = None
    seen = set()
    for version, windows, evidence in candidates:
        windows = list(windows)
        row = evaluate(version, windows, evidence)
        signature = (row.pop('calendar'), [(w['benchmark'], w['benchmark_dd']) for w in windows])
        if version in seen or (reference is not None and signature != reference):
            raise ValueError('duplicate or incomparable')
        seen.add(version)
        reference = signature
        results.append(row)
    winners = sorted((r for r in results if not r['reasons']),
                     key=lambda r: (-r['worst_excess'], r['max_dd'], r['version']))
    for i, row in enumerate(winners, 1):
        row['rank'] = i
    return results, [r['version'] for r in winners]


def paper_gate(candidates, kill_file):
    return Gate(screen(candidates)[1], kill_file)
