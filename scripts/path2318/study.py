"""Minute replay of the frozen Monday cohorts (#2318), no live data."""
import csv
import gzip
import json
from collections import defaultdict
from datetime import date, timedelta

import numpy as np

FIXED = (48, 96, 120)
RULES = (*FIXED, 'scale_hour', 'even_hour', 'scale_min', 'even_min', 'hedge', 'hedge_scale')
MINUTES = 120 * 60


def write(name, rows):
    with open(name+'.csv', 'w') as f:
        out = csv.DictWriter(f, fieldnames=rows[0], lineterminator='\n')
        out.writeheader()
        for row in rows:
            out.writerow({k: round(float(v), 8) if isinstance(v, (float, np.floating)) else v
                          for k, v in row.items()})


def leg(quotes, marks, events):
    q, m = np.asarray(quotes, float), np.asarray(marks, float)
    for name, vec in [('quotes', q), ('marks', m)]:
        if vec.shape != (MINUTES + 1,) or not np.all(np.isfinite(vec) & (vec > 0)):
            raise ValueError(name)
    m = m / q[0]
    q = q / q[0]
    payments = np.zeros(MINUTES + 1)
    past = [e for e in events if e[0] <= 0]
    if not past or past[-1][0] <= -8:
        raise ValueError('funding start')
    last, interval, _ = past[-1]
    for h, i, rate in events:
        if h <= 0:
            continue
        if not (h <= 120 and h > last and i > 0 and np.isfinite(rate)):
            raise ValueError('funding event')
        if h-last != i and not (i != interval and 0 < h-last < i and h % i == 0):
            raise ValueError('funding gap')
        payments[h * 60] = m[h * 60] * rate
        last, interval = h, i
    if 120-last >= interval:
        raise ValueError('funding end')
    return q, m, payments.cumsum()


def load():
    groups = defaultdict(list)
    with open('entries.csv') as f:
        for r in csv.DictReader(f):
            groups[r['day']].append(r)
    data = {}
    for i in range(8):
        with gzip.open(f'path{i}.gz', 'rt') as f:
            for day, coin, *raw in map(json.loads, f):
                key = day, coin
                if key in data or day not in groups:
                    raise ValueError(key)
                try:
                    data[key] = leg(*raw)
                except ValueError as exc:
                    data[key] = str(exc)
    days = defaultdict(list)
    audit = []
    for day, rows in sorted(groups.items()):
        block, regime = rows[0]['block'], rows[0]['regime']
        d = date.fromisoformat(day)
        start, end = {'early': (date(2021, 12, 1), date(2024, 1, 1)),
                      'late': (date(2024, 1, 1), date(2026, 12, 1))}[block]
        if d.weekday() or not (start <= d and d+timedelta(days=5) < end):
            raise ValueError(day)
        if len(set(r['coin'] for r in rows)) != len(rows):
            raise ValueError('duplicate coin')
        for family in ('reference', 'pair_eth'):
            active = [r for r in rows if int(r[family])]
            if not active:
                continue
            weights = [(float(r['distance']), int(r[family])) for r in active]
            legs, errors = [], []
            for coin in ['ETHUSDT']+[r['coin'] for r in active]:
                item = data.get((day, coin), 'missing')
                if isinstance(item, str):
                    errors.append(coin+' '+item)
                else:
                    legs.append(item)
            audit.append(dict(block=block, family=family, day=day, regime=regime,
                              reason=' | '.join(errors)))
            if not errors:
                days[block, family].append((day, regime, weights, tuple(map(np.stack, zip(*legs)))))
    write('coverage', audit)
    if len(days) != 4:
        raise ValueError('Incomplete cohorts')
    return days


def sizes(cash, weights):
    p = [side*min(1000, .9*cash, .01*cash/dist)/6 for dist, side in weights]
    return np.array([-sum(p), *p])


def first(mask):
    return int(mask.argmax()) if mask.any() else len(mask)


def simulate(cash, weights, legs, rule, fee):
    """Hold inventory constant between fills. A positive funding value is a debit."""
    q, m, cumulative = legs
    pos = sizes(cash, weights)  # signed quantity in units of initial quote value
    nominal = abs(pos).sum()
    horizon = 60 * rule if rule in FIXED else MINUTES
    dynamic = rule in ('hedge', 'hedge_scale')
    scale = rule in ('scale_hour', 'scale_min', 'hedge_scale')
    even = rule in ('even_min', 'even_hour')
    step = 60 if rule in ('scale_hour', 'even_hour') else 1
    gross, fees, funding = -pos.sum(), fee*nominal, 0.
    paths = [np.array([-2*fees])]
    reason = 'time'
    thirds = hedges = t = 0
    hedge_turnover = 0.
    while t < horizon:
        # Scan the path up through the next mandatory fill. At t > 0 include
        # the post-trade mark, but never charge that minute's funding twice.
        limit = min(horizon, ((max(0,t-1)//1440)+1)*1440+1) if dynamic else horizon
        start = max(1, t)
        span = slice(start, limit+1)
        exposure = abs(pos) @ m[:, span]
        debits = funding + pos @ (cumulative[:, span] - cumulative[:, t:t+1])
        marked = gross + pos @ m[:, span] - fees - fee*exposure - debits
        liq = start + first(cash + marked <= .05*exposure)
        fill, reduce_by = limit, 0
        if (scale and thirds < 2) or even:
            k = (-start) % step
            signals = marked[k:-1:step]
            trigger = first(signals >= nominal*.01*(1+thirds))
            if even:
                # The break-even rule has no interim position changes.
                trigger += first(signals[trigger:] <= 0)
            if trigger < len(signals):
                fill = start + k + (trigger+1)*step
                if even:
                    reason = 'even'
                else:
                    reduce_by = 1 + int(thirds == 0 and signals[trigger] >= nominal*.02)
        t = min(liq, fill)
        paths.append(marked[:t-start+1])
        funding = debits[t-start]
        if liq <= fill:
            reason = 'liquidation'
            gross += pos @ m[:, t]
            fees += (fee+.01)*exposure[t-start]
            break
        if t == horizon or reason == 'even':
            target = np.zeros_like(pos)
        else:
            target = pos * ((3-thirds-reduce_by)/(3-thirds))
            thirds += reduce_by
            if dynamic and (t-1) % 1440 == 0:
                # One net order, even when both decisions happen together.
                # Quantities are fixed on the previous minute's mark.
                target[0] = -(target[1:] @ m[1:, t-1])/m[0, t-1]
                hedges += 1
                hedge_turnover += abs(target[0]-pos[0])*q[0, t]
        order = target-pos
        gross -= order @ q[:, t]
        fees += fee*(abs(order) @ q[:, t])
        pos = target
        if reason == 'even':
            break
    net = gross-fees-funding
    path = np.concatenate([*paths, [net]])
    high = max(0., path.max())
    return dict(net=net, gross=gross, fees=fees, funding=funding, nominal=nominal,
                exit_min=t, reason=reason, thirds=thirds, hedges=hedges,
                hedge_fill_turnover=hedge_turnover, high=high, giveback=high-net, path=path)


def account(rows, rule, fee, skip=()):
    cash = peak = 1000.
    dd = 0.
    log = []
    for day, regime, weights, legs in rows:
        if day in skip:
            continue
        result = simulate(cash, weights, legs, rule, fee)
        equity = cash + result.pop('path')
        highs = np.maximum(peak, np.maximum.accumulate(equity))
        peak = highs[-1]
        dd = max(dd, (1-equity/highs).max())
        cash += result['net']
        log.append(dict(day=day, regime=regime, balance=cash, **result))
        if cash <= 0 or result['reason'] == 'liquidation':
            break
    return dict(n=len(log), net=cash-1000, dd=100*dd,
                liq=any(t['reason']=='liquidation' for t in log)), log


def run():
    results, ledger = [], []
    for (block, family), rows in sorted(load().items()):
        cohort = []
        for rule in RULES:
            key = dict(block=block, family=family, rule=rule)
            row = key.copy()
            for mult in (1, 2):
                args = rows, rule, .001*mult
                full, log = account(*args)
                skip = [t['day'] for t in sorted(log, key=lambda x: -x['net'])[:5]]
                stress, trim = account(*args, skip)
                for n, lines in ((0, log), (5, trim)):
                    ledger.extend(dict(**key, cost=mult, trim=n, **t) for t in lines)
                if mult == 1:
                    row.update(**full, ex5=stress['net'])
                    row.update({name: sum(t[name] for t in log) for name in ('gross','fees','funding')})
                    row.update(scaled=sum(t['thirds'] > 0 for t in log),
                               even=sum(t['reason']=='even' for t in log),
                               even_loss=sum(t['reason']=='even' and t['net'] < 0 for t in log))
                else:
                    row.update(double=full['net'], double_dd=full['dd'], combined=stress['net'])
                row['any_liq'] = bool(row.get('any_liq') or full['liq'] or stress['liq'])
            cohort.append(row)
        ref = next(r for r in cohort if r['rule']==96)
        for row in cohort:
            row['passed'] = (row['n'] >= 30 and row['net'] > max(0, ref['net']) and
                             row['combined'] > 0 and not row['any_liq'] and row['dd'] <= ref['dd'])
        results.extend(cohort)
    write('results', results)
    write('ledger', ledger)


if __name__ == '__main__':
    run()
