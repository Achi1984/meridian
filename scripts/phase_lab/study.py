"""Offline attribution of closed BTC swaps. No executable portfolio."""
import json
import math
import sys
from pathlib import Path
from statistics import median, pstdev

BAR = 900000
DAY = BAR * 96


def phase(hour, day, volatility, rebound):
    if hour <= -.03 or day <= -.08:
        return 'crash'
    if rebound >= .03 and day < 0 and hour > 0:
        return 'recovery'
    if volatility >= .006:
        return 'volatile'
    if day <= -.01:
        return 'down'
    if day >= .03:
        return 'strong_up'
    return 'up' if day >= .01 else 'range'


def confirm(current, previous, raw):
    return raw if raw == 'crash' or previous == raw else current


def timeline(bars):
    prices, volume, impact, returns = [], [], [], []
    current = previous = 'unknown'
    result = {}
    for i, b in enumerate(bars):
        t, p, v = b['time'], b['close'], b['volume']
        if (type(t) != int or t % BAR or (i and t != bars[i-1]['time'] + BAR)
                or not all(type(x) in (float, int) and math.isfinite(x) and x > 0 for x in (p,v))):
            raise ValueError('invalid series')
        prices.append(p)
        volume.append(v)
        if not i:
            continue
        r = p / prices[-2] - 1
        returns.append(r)
        impact.append(abs(r) / (.01 * v * p))
        if i < 97:
            continue
        raw = phase(p/prices[-5]-1, p/prices[-97]-1, pstdev(returns[-96:]), p/min(prices[-96:])-1)
        current = confirm(current, previous, raw)
        previous = raw
        ratio = v / median(volume[-97:-1])
        cap = 2 * median(impact[-97:-1])
        result[t+BAR] = dict(phase=current, raw=raw, volume_ratio=ratio, impact=impact[-1],
                             cap=cap, liquid=ratio >= .5 and cap > 0 and impact[-1] <= cap)
    return result


def summarize(values):
    total = math.fsum(values)
    losses = -math.fsum(x for x in values if x < 0)
    return dict(n=len(values), net=total,
                ex_best=total-max(values) if values else None,
                pf=math.fsum(x for x in values if x > 0)/losses if losses else None)


def attribute(account, signals):
    groups = {k: [] for k in ('all','unknown','control','phase','liquidity','both','blocked')}
    phases, log, seen = {}, [], set()
    for tr in account['trades']:
        t, side, net = tr['entry_time'], tr['side'], tr['net']
        if (t in seen or t != tr['signal_time'] + BAR or t > tr['exit_time']
                or side not in (-1,1) or not math.isfinite(net)):
            raise ValueError('invalid trade')
        seen.add(t)
        x = signals.get(t, dict(phase='unknown', liquid=False))
        label = x['phase']
        allowed = label in (('up','strong_up','range','recovery') if side == 1
                            else ('down','range','crash'))
        liquid = x['liquid']
        phases.setdefault(label, []).append(net)
        groups['all'].append(net)
        if label == 'unknown':
            groups['unknown'].append(net)
            log.append(dict(at=t, side=side, net=net, allowed=None, **x))
            continue
        groups['control'].append(net)
        if allowed:
            groups['phase'].append(net)
        if liquid:
            groups['liquidity'].append(net)
        groups['both' if allowed and liquid else 'blocked'].append(net)
        log.append(dict(at=t, side=side, net=net, allowed=allowed, **x))
    return dict(groups={k:summarize(v) for k,v in groups.items()},
                phases={k:summarize(v) for k,v in phases.items()}, log=log,
                open=account.get('summary',account).get('open'))


def screen(base, stress, mode, *, days=0, adjusted_p=None, reviewed=False, marked_dd=None):
    a, b = base['groups'][mode], stress['groups'][mode]
    reasons = []
    if days < 30:
        reasons.append('forward_30d_unverified')
    if adjusted_p is None or not 0 <= adjusted_p < .05:
        reasons.append('multiple_testing_unverified')
    if reviewed is not True:
        reasons.append('independent_review_pending')
    if any(row['groups']['unknown']['n'] for row in (base,stress)):
        reasons.append('incomplete_history')
    if a['n'] < 100:
        reasons.append('sample')
    if a['pf'] is None or a['pf'] < 1.3:
        reasons.append('profit_factor')
    for key, row in [('base',a),('stress',b)]:
        if row['net'] <= 0 or (row['ex_best'] or 0) <= 0:
            reasons.append(key)
    delta = a['net'] - base['groups']['control']['net']
    if delta <= 0 or b['net'] <= stress['groups']['control']['net']:
        reasons.append('benchmark')
    if marked_dd is None or not 0 <= marked_dd < .10:
        reasons.append('marked_drawdown_unverified')
    return dict(mode=mode, delta=delta, net=a['net'], stress=b['net'], blockers=reasons)


def run(folder, maker=None, archive=None):
    bars = json.loads((folder/'history.json').read_text())['bars']
    if len(bars) != 60*96:
        raise ValueError('expected 60 days')
    signals = timeline(bars)
    records = json.loads((folder/'trades.json').read_text())
    pairs = {}
    for a,b,ids in [('train','train_stress',range(7,11)),('desk','desk_stress',[11,12]),
                    ('quant','quant_stress',range(15,21)),('holdout','stress',range(1,6))]:
        for i in ids:
            key, other = f'{a}-LS{i:02}', f'{b}-LS{i:02}'
            if all(records.get(k,{}).get('status') == 'ok' for k in (key,other)):
                pairs[key] = (records[key], records[other])
    if maker and (maker/'development.json').exists():
        data = json.loads((maker/'development.json').read_text())
        for key in data:
            if key.endswith('-x1'):
                pairs[key[:-3]] = (data[key], data[key[:-1]+'2'])
    fixed = timeline(json.loads((archive/'history.json').read_text())['bars']) if archive else signals
    rows, ranking = {}, {}
    for name, (a,b) in pairs.items():
        group = 'maker' if name.startswith('M-') else name.split('-')[0]
        source = fixed if group == 'maker' else signals
        base, stress = attribute(a,source), attribute(b,source)
        rows[name] = dict(base=base,stress=stress)
        for mode in ('phase','liquidity','both'):
            ranking.setdefault(group,[]).append(dict(name=name,**screen(base,stress,mode)))
    if not rows:
        raise ValueError('no comparisons')
    return dict(end=max(signals), latest=signals[max(signals)], timeline=signals,
                rows=rows, ranking={k:sorted(v,key=lambda x:-x['net']) for k,v in ranking.items()}, winners=[])


if __name__ == '__main__':
    report = run(Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]))
    Path('phases.json').write_text(json.dumps(report,allow_nan=False))
    print('### V12.26–29 · BTC · geschlossene Trades in USDT · keine Freigabe')
    print('Datenende UTC (ms)',report['end'],'·',report['latest']['phase'])
    print('\n|Kohorte|n|Kontrolle vergleichbar|Phase|Liquidität|Beide|Beide Stress|Unbekannt|')
    print('|---|---:|---:|---:|---:|---:|---:|---:|')
    for key, row in report['rows'].items():
        g = row['base']['groups']
        values = [g[k]['net'] for k in ('control','phase','liquidity','both')]
        values.append(row['stress']['groups']['both']['net'])
        unknown = row['base']['phases'].get('unknown',{}).get('n',0)
        print('|',key,'|',g['control']['n'],'|','|'.join(f'{v:.2f}' for v in values),'|',unknown,'|')
