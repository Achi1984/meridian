"""BTC-USDT-SWAP event study. Public research archive only."""
from collections import defaultdict
import json
from math import fsum, isfinite
from pathlib import Path
from statistics import median
import sys

BAR = 900000
DAY = 96 * BAR
NOTIONAL = 1000


def validate(data):
    bars, rates = data['bars'], data['rates']
    if len(bars) != 60*96 or bars[0]['time'] % DAY:
        raise ValueError('expected 60 full UTC days')
    for i, b in enumerate(bars):
        if type(b['time']) != int or b['time'] != bars[0]['time'] + i*BAR:
            raise ValueError('time gap or duplicate')
        for k in ('open','close','volume'):
            if type(b[k]) not in (int,float) or not isfinite(b[k]) or b[k] <= 0:
                raise ValueError(k)
        if b['time'] % (DAY//3) == 0:
            rate = rates.get(str(b['time']))
            if type(rate) not in (int,float) or not isfinite(rate):
                raise ValueError('missing funding')
    return bars, rates


def signal(bars, i):
    # Before i opens, compare four completed bars to 24 earlier hours.
    recent = bars[i-4:i]
    move = recent[-1]['close']/recent[0]['open'] - 1
    if abs(move) < .006:
        return None
    def vol(j):
        return fsum(b['volume'] for b in bars[j-4:j])
    ratio = vol(i)/median(vol(j) for j in range(i-96,i,4))
    return dict(move=move, ratio=ratio, volume='low' if ratio < .5 else
                'high' if ratio >= 2 else 'normal')


def study(data):
    bars, rates = validate(data)
    events = []
    # Entry after the signal, exit at next hour open. No cross-window trades.
    for i in range(100,len(bars)-4,4):
        if i < 42*96 <= i+4:
            continue
        s = signal(bars,i)
        if not s:
            continue
        entry, exit_bar = bars[i], bars[i+4]
        t, end = entry['time'], exit_bar['time']
        qty = NOTIONAL/entry['open']
        # Existing position pays at exit boundary, new position enters after funding.
        funding = (qty*exit_bar['open']*rates[str(end)] if end % (DAY//3)==0 else 0)
        cost = qty*(entry['open']+exit_bar['open'])*.0007
        for idea, sign in [('trend',1),('reversal',-1)]:
            side = sign if s['move'] > 0 else -sign
            gross = side*qty*(exit_bar['open']-entry['open'])
            net = gross-side*funding-cost
            events.append(dict(**s, idea=idea, start=t,end=end, side=side,
                               window='early' if i < 42*96 else 'late',
                               gross=gross, funding=side*funding, cost=cost,
                               net=net, stress=net-cost))
    return events


def summarize(events):
    buckets = defaultdict(list)
    for e in events:
        if e['volume'] != 'low':
            buckets[e['window'],e['idea'],'normal+high'].append(e)
        for volume in ('all',e['volume']):
            buckets[e['window'],e['idea'],volume].append(e)
    rows = []
    for (window,idea,volume), group in sorted(buckets.items()):
        net = fsum(e['net'] for e in group)
        stress = fsum(e['stress'] for e in group)
        rows.append(dict(window=window,idea=idea,volume=volume,n=len(group),
                         days=len({e['start']//DAY for e in group}),net=net,
                         mean=net/len(group),stress=stress,
                         ex_best=stress-max(e['stress'] for e in group)))
    return rows


if __name__ == '__main__':
    data = json.loads(Path(sys.argv[1]).read_text())
    events = study(data)
    rows = summarize(events)
    Path('hunter.json').write_text(json.dumps(dict(events=events,rows=rows,
        end=data['bars'][-1]['time']+BAR),allow_nan=False))
    print('### V12.30 · BTC · USDT je 1.000 USDT Nominalwert je Ereignis')
    print('\n|Fenster|Idee|Volumen|n|Tage|Netto gesamt|Ø netto|Stress|Stress ohne besten|')
    print('|---|---|---|---:|---:|---:|---:|---:|---:|')
    for r in rows:
        print('|{window}|{idea}|{volume}|{n}|{days}|{net:.2f}|{mean:.2f}|{stress:.2f}|{ex_best:.2f}|'.format(**r))
