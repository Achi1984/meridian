"""M19.116–117. Frozen ALGO paths, separate market filters, no deployment."""
import csv
import json
import math
from datetime import datetime, timezone
from pathlib import Path
import sys

import numpy as np
from history import guard, M
from weeks import prepare, account, summarize, top5, weekly, NAMES

Q = 15*M
COINS = ('BTC','ETH','ADA','DOGE','SOL','XRP')
START = 1704067200000  # 2024-01-01 UTC
END = 1797811200000    # 2026-12-21 UTC, exclusive
FILTERS = ('base','BTC','ETH','breadth','two_of_three')


def signals(root, times):
    guard(END)
    tables = {}
    for symbol in COINS:
        folder = 'm193' if symbol in COINS[:2] else 'm195transfer'
        with np.load(root/folder/f'{symbol}_perp.npz',allow_pickle=False) as data:
            t = data['time']
            guard(int(t.max())+Q)
            if not np.array_equal(t,np.arange(START,END,Q)):
                raise ValueError(f'{symbol} gaps')
            tables[symbol] = data['close']
    return {ts:features(tables,ts) for ts in times if START<=ts<END}


def features(tables, ts):
    guard(ts)
    if ts%Q or ts<START+97*Q or ts>=END:
        raise ValueError('time coverage')
    k = (ts-START)//Q - 1
    changes = []
    for sym in COINS:
        last, prior = float(tables[sym][k]), float(tables[sym][k-96])
        if not (0 < last < math.inf and 0 < prior < math.inf):
            raise ValueError('invalid close')
        changes.append(last/prior-1)
    btc,eth = changes[:2]
    fraction = sum(r>0 for r in changes[2:])/4
    flags = (btc>0,eth>0,fraction>.5)
    return dict(BTC=flags[0],ETH=flags[1],breadth=flags[2],two_of_three=sum(flags)>=2,
                btc_pct=100*btc,eth_pct=100*eth,breadth_pct=100*fraction)


def iso(t):
    return datetime.fromtimestamp(t/1000,timezone.utc).isocalendar()[:2]


def select(records):
    free = 0
    for row in records:
        if row[0]+5*M >= free:
            free = row[3]
            yield row


def loss_rows(period,bp,ledgers,profiles):
    groups = {name:weekly(v) for name,v in ledgers.items()}
    for name in NAMES:
        other = groups[next(n for n in NAMES if n!=name)]
        for label,sign in [('loss',-1),('win',1)]:
            keys = [k for k,v in groups[name].items() if v*sign>0]
            shared = [k for k in keys if other.get(k,0)*sign>0]
            for scope,subset in [('own',keys),('shared',shared)]:
                batches = [profiles[name][k] for k in subset]
                row = dict(period=period,bp=bp,model=name,sign=label,scope=scope,
                           weeks=len(subset),trades=sum(map(len,batches)),
                           net=sum(groups[name][k] for k in subset),
                           with_market=sum(all('btc_pct' in x for x in batch) for batch in batches))
                for feature in ('range5_pct','btc_pct','eth_pct','breadth_pct','two_of_three'):
                    stats = [sum(x[feature] for x in batch)/len(batch)
                             for batch in batches if all(feature in x for x in batch)]
                    row[feature] = (sum(stats)/len(stats) if stats else None)
                yield row


def run(root=Path('/tmp')):
    guard(END)
    paths = root/'m195/paths'
    items = prepare(root/'m198out',root/'m194/ALGO_bars.json',paths)
    times = [r[0] for r in items['OI']]
    info = signals(root,times)
    for t in times:
        guard(t+720*M)
        b = json.loads((paths/f'{t}.json').read_bytes())[:5]
        info.setdefault(t,{})['range5_pct'] = 100*(max(x['high'] for x in b)/min(x['low'] for x in b)-1)
    results, losses = [], []
    frozen = json.loads(Path(__file__).with_name('capital.json').read_text())
    for period,start in [('all',0),('2024-26',START),('2026',1767225600000)]:
        for bp in (7,14):
            ledgers, profiles = {}, {}
            for name in NAMES:
                part = [r for r in items[name] if start<=r[0]<END]
                base = account(part,bp,1.)[0]
                ledgers[name] = base
                profiles[name] = {}
                accepted = list(select(part))
                if [x[3] for x in accepted] != [x[0] for x in base]:
                    raise ValueError('selection')
                for t,_,_,exit_ms,_ in accepted:
                    profiles[name].setdefault(iso(exit_ms),[]).append(info[t])
                excluded = top5(weekly(base))
                ref = summarize(base,excluded)
                if period in ('all','2026'):
                    known = frozen[name][period][str(bp)]['scheduled']
                    if round(ref['total'],6)!=known['net'] or round(ref['own'],6)!=known['without_best5']:
                        raise ValueError('ALGO mismatch')
                for filt in (('base',) if period=='all' else FILTERS):
                    kept = [r for r in part if filt=='base' or info[r[0]][filt]]
                    tr = account(kept,bp,1.)[0] if kept else []
                    s = summarize(tr,excluded)
                    results.append(dict(period=period,bp=bp,model=name,rule=filt,
                                        signals=len(part),selected=len(kept),trades=s['n'],weeks=s['weeks'],
                                        net=s['total'],closed_dd_pct=s['dd_pct'],own_ex5=s['own'],base_ex5=s['common'],
                                        passes=bool(s['own'] is not None and s['own']>max(0,ref['own'])
                                                    and s['common']>0 and s['dd_pct']<=ref['dd_pct']
                                                    and s['total']>=.9*ref['total'])))
            losses.extend(loss_rows(period,bp,ledgers,profiles))
    return results,losses


def write(rows,path):
    with open(path,'w',newline='') as f:
        writer = csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n')
        writer.writeheader()
        for row in rows:
            writer.writerow({k:round(v,6) if type(v) is float else v for k,v in row.items()})


if __name__=='__main__':
    r,l = run(Path(sys.argv[1]) if len(sys.argv)>1 else Path('/tmp'))
    write(r,'regime120.csv')
    write(l,'loss120.csv')
