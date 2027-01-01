"""Recompute all descriptive metrics from the checked market ledger."""
import csv, json, math, sys
from itertools import groupby
from statistics import mean
from pathlib import Path
from markets import MARKETS


def nominal(t,bp):
    return (t['side']*(t['exit']-t['entry'])+t['funding']-bp/10000*(t['entry']+t['exit']))/t['entry']


def score(t,bp=8):
    return nominal(t,bp)*t['entry']/(abs(t['entry']-t['stop'])+.0016*t['entry'])


def account(rows):
    occupied = -1
    events = []
    for start,group in groupby(sorted(rows,key=lambda t:t['start']),key=lambda t:t['start']):
        if start<=occupied:
            continue
        legs = list(group)
        occupied = max(t['end'] for t in legs)
        events.append([mean(nominal(t,bp) for t in legs) for bp in (11,22)])
    def final(r):
        return 1000*math.prod(1+.03*x for x in r)
    if not events:
        return [0]
    base,stress = map(list,zip(*events))
    return [len(base),final(base),final(stress),final(sorted(base)[:-1])]


def collect(paths):
    data,meta = [],{}
    for path in paths:
        for line in Path(path).read_text().splitlines():
            if line.startswith('META '):
                s,y,*other = json.loads(line[5:])
                assert (s,y) not in meta
                meta[s,y] = other
            else:
                label,s,y,row = line.split(' ',3)
                assert label=='FILL'
                data.append(dict(symbol=s,year=int(y),**json.loads(row)))
    assert set(meta)=={(s+'USDT',y) for s in MARKETS for y in range(2024,2027)}
    for (s,y),m in sorted(meta.items()):
        trades = [t for t in data if t['symbol']==s and t['year']==y]
        if m[0]=='ERROR':
            assert not trades
            print('ERROR',s,y,m)
            continue
        for lane in ['flush','noOI','trend']:
            rows = [t for t in trades if t['lane']==lane]
            if lane!='trend':
                assert len(rows)==m[4][lane]
            assert all(b['start']>a['end'] for a,b in zip(rows,rows[1:]))
            for t in rows:
                assert t['start']<=t['end'] and math.isfinite(score(t))
                assert (t['entry']-t['stop'])*t['side']>.016*t['entry']
    return sorted(data,key=lambda t:(t['symbol'],t['year'],t['lane'],t['start'])),meta


def summary(data,meta):
    valid = [m for m in meta.values() if m[0]!='ERROR']
    print('coverage',len(valid),sum(m[0] for m in valid),sum(m[1] for m in valid),sum(len(m[3]) for m in valid))
    print({k:sum(m[4].get(k,0) for m in valid) for k in ('shock','covered','oi_drop','confirmed','eligible')})
    for lane in ('trend','flush','noOI'):
        a = [t for t in data if t['lane']==lane]
        if not a:
            print(lane,'none')
            continue
        def total(rows,bp=8):
            return sum(score(t,bp) for t in rows)
        def by(key):
            return {k:round(total([t for t in a if t[key]==k]),5) for k in sorted(set(t[key] for t in a))}
        print(lane,len(a),*[round(total(a,b),5) for b in (8,16,14)],'avg',round(total(a)/len(a),5),
              'ex10',round(sum(sorted(map(score,a))[:-10]),5),'exMarket',round(total(a)-max(by('symbol').values()),4),
              'exYear',round(total(a)-max(by('year').values()),4))
        print(by('year'),by('side'),by('symbol'))
        sample = [t for t in a if t['year']==2026]
        if sample:
            print('account',account(sample),'bp per fill',len(sample),
                  [round(mean(nominal(t,c) for t in sample)*10000,4) for c in (7,14,11,22)])
        print('new17',len([t for t in a if t['symbol'] not in ['BTCUSDT','ETHUSDT','SOLUSDT']]),
              total([t for t in a if t['symbol'] not in ['BTCUSDT','ETHUSDT','SOLUSDT']]))
    trend = [t for t in data if t['lane']=='trend' and t['symbol'] in ('BTCUSDT','ETHUSDT','SOLUSDT')]
    print('original3',len(trend),sum(map(score,trend)))


if __name__=='__main__':
    data,meta = collect(sys.argv[1:] or ['ledger.txt'])
    summary(data,meta)
