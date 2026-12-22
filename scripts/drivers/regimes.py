"""One-factor-at-a-time attribution of NQ continuation returns, #2284."""
from collections import defaultdict
from datetime import date
from math import fsum, isfinite
from statistics import median, pstdev

GROUPS = {
    'trend': ('up', 'down', 'unknown'),
    'vol': ('high', 'low', 'unknown'),
    'expiry': ('near', 'other'),
    'macro': ('event', 'other'),
}


def label(days, macro):
    """Use every valid pause in order, even pauses with no trading signal.

    A macro entry means a release or rate decision on this NY date. Dates
    outside that union are ordinary sessions. The calendar must cover all days.
    """
    closes, returns, vols, labels = [], [], [], {}
    last = None
    for row in days:
        day, px = row['day'], row['close']
        d = date.fromisoformat(day)
        if d.weekday() > 3 or (last and d <= last) or day != d.isoformat():
            raise ValueError(f'not an ordered Mon-Thu session: {day}')
        if not isfinite(px) or px <= 0:
            raise ValueError(f'invalid close: {day}')
        trend = vol = 'unknown'
        if closes:
            returns.append(px / closes[-1] - 1)
        if len(returns) >= 20:
            trend = 'up' if px > closes[-20] else 'down'
            current = pstdev(returns[-20:])
            if len(vols) >= 60:
                vol = 'high' if current > median(vols[-60:]) else 'low'
            vols.append(current)
        labels[day] = dict(
            trend=trend, vol=vol,
            expiry='near' if d.month % 3 == 0 and 8 <= d.day <= 22 else 'other',
            macro='event' if macro.get(day) else 'other',
        )
        closes.append(px)
        last = d
    return labels


def _stats(rows):
    out = {'n': len(rows)}
    for field in ('net', 'stress'):
        values = sorted(r[field] for r in rows)
        out[field] = fsum(values) / len(values) if values else None
        keep = values[:-5]
        out[field+'_ex5'] = fsum(keep) / len(keep) if keep else None
    return out


def compare(labels, trades):
    """Attribution within one rule and period, in bp per trade.

    Sum the contributions across labels of ONE factor to recover the period
    mean. Omitting a label keeps all other labels, including unknowns.
    Ex-five ranks the remaining trades separately under each cost assumption.
    """
    groups = defaultdict(list)
    rules, seen = set(), set()
    for r in trades:
        day, rule = r['day'], r['rule']
        if (day, rule) in seen or day not in labels or day[:4] not in ('2024','2025','2026'):
            raise ValueError(f'invalid or duplicate observation: {day} {rule}')
        if not (isfinite(r['net']) and isfinite(r['stress'])):
            raise ValueError(f'invalid returns: {day} {rule}')
        rules.add(rule)
        seen.add((day,rule))
        groups[rule, '2026' if day[:4] == '2026' else '2024-25'].append(r)
    result = []
    for rule in sorted(rules):
        for period in ('2024-25', '2026'):
            total = groups[rule,period]
            for factor, names in GROUPS.items():
                for name in names:
                    yes, no = [], []
                    for r in total:
                        value = labels[r['day']][factor]
                        if value not in names:
                            raise ValueError(f'bad label: {factor} {value}')
                        (yes if value == name else no).append(r)
                    row = dict(rule=rule, period=period, factor=factor,
                               label=name, **_stats(yes))
                    for f in ('net', 'stress'):
                        row[f+'_contribution'] = (
                            fsum(r[f] for r in yes)/len(total) if total else None
                        )
                    row.update({'without_'+k:v for k,v in _stats(no).items()})
                    result.append(row)
    return result
