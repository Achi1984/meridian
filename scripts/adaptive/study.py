"""Exploratory replay of #2298. Bar 65 opens at entry."""
import csv
import json
from collections import defaultdict
from statistics import mean

MODES = ('240', 'trail', 'adaptive')


def signals(bars, oi, t, minute, side):
    """Use only the last completed bars and delayed UTC grid observations."""
    i = 65 + minute
    v = [b[4] for b in bars[i-20:i]]
    c = [b[3] for b in bars[i-65:i]]
    volume = 3*sum(v[-5:]) > sum(v[:-5])
    path = sum(abs(x-y) for x,y in zip(c[-16:-1], c[-15:]))
    efficient = path > 0 and side*(c[-1]-c[-16]) >= .30*path
    sma = mean(c[-60:])
    aligned = side*(c[-1]-sma)>0 and side*(sma-mean(c[:-5]))>0
    stamp = (t + 60*minute - 300)//300*300
    if stamp not in oi or stamp-900 not in oi:
        return None
    rising = oi[stamp] > oi[stamp-900]
    return tuple(map(int, (volume, rising, efficient, aligned)))


def width(votes):
    if votes is None:
        return 75
    return (50,50,75,100,100)[sum(votes)]


def replay(row, bars, oi, mode):
    assert mode in MODES and len(bars)==306
    side = int(row['direction'])
    t = int(row['time'])
    entry = bars[65][0]
    best = side*entry
    stop = None
    gap = 75
    audit = []
    px = bars[305][0]
    minute = 240
    if mode!='240':
        for m in range(240):
            o,h,l,_,_ = bars[65+m]
            if stop is not None and min(side*h,side*l)<=stop:
                px = side*min(side*o, stop)
                minute = m
                break
            best = max(best,side*h,side*l)
            if mode=='adaptive' and (m+1)%5==0 and m+1<240:
                votes = signals(bars,oi,t,m+1,side)
                gap = width(votes)
                audit.append('NA' if votes is None else ''.join(map(str,votes)))
            if best-side*entry >= entry*.01-1e-10:
                candidate = best - gap/10000*abs(best)
                stop = candidate if stop is None else max(candidate,stop)
    gross = side*(px-entry)*1000/entry
    cost = .001*(1000+1000*px/entry)
    funding = float(row['funding_paid']) if int(row['funding_time'])<=t+60*minute else 0
    return dict(mode=mode,minute=minute,price=px,gross=gross,cost=cost,funding=funding,
                net=gross-cost-funding,stress=gross-2*cost-funding,
                updates=len(audit),missing=audit.count('NA'),votes='|'.join(audit))


def stats(rows):
    equity = peak = dd = 0
    for row in rows:
        equity += row['net']
        peak = max(peak,equity)
        dd = max(dd,peak-equity)
    def avg(field,trim=0):
        return mean(sorted(r[field] for r in rows)[:len(rows)-trim])
    longs = sum(r['direction']==1 for r in rows)
    return dict(n=len(rows),long=longs,short=len(rows)-longs,net=avg('net'),total=equity,
                dd=dd,double=avg('stress'),ex5=avg('net',5),double_ex5=avg('stress',5),
                updates=sum(r['updates'] for r in rows),missing=sum(r['missing'] for r in rows))


def write(path,rows):
    with open(path,'w',newline='') as f:
        out = csv.DictWriter(f, fieldnames=rows[0],lineterminator='\n')
        out.writeheader()
        for row in rows:
            out.writerow({k:f'{v:.8f}' if isinstance(v,float) else v for k,v in row.items()})


def main():
    with open('entries.csv') as f:
        entries = sorted(csv.DictReader(f),key=lambda r:r['day'])
    with open('data.jsonl') as f:
        data = {(d,c):(b,{int(k):v for k,v in oi.items()}) for d,c,b,oi in map(json.loads,f)}
    with open('controls.csv') as f:
        controls = {(r['day'],r['coin'],r['rule'],r['mode']):r for r in csv.DictReader(f)}
    assert len(entries)==226 and len(data)==216 and len(controls)==452
    groups = defaultdict(list)
    ledger = []
    for r in entries:
        day,coin,rule,period = (r[k] for k in ('day','coin','rule','period'))
        b,oi = data[day,coin]
        assert b[65][0]==float(r['entry'])
        for mode in MODES:
            result = replay(r,b,oi,mode)
            if mode!='adaptive':
                ref = controls[day,coin,rule,mode]
                assert all(abs(result[k]-float(ref[k]))<1e-7 for k in ('net','stress'))
            row = dict(day=day,coin=coin,rule=rule,period=period,direction=int(r['direction']),**result)
            groups[coin,rule,period,mode].append(row)
            ledger.append(row)
    summary = []
    for (coin,rule,period,mode),rows in sorted(groups.items()):
        assert len({r['day'] for r in rows})==len(rows)
        st = stats(rows)
        refs = [stats(groups[coin,rule,period,m]) for m in MODES[:2]]
        passed = (min(st['long'],st['short'])>=10 and st['double_ex5']>0
                  and all(st['net']>r['net'] and st['dd']<=r['dd'] for r in refs))
        summary.append(dict(coin=coin,rule=rule,period=period,mode=mode,**st,
                            passed=passed if mode=='adaptive' else ''))
    assert len(summary)==24
    write('ledger.csv',ledger)
    write('summary.csv',summary)


if __name__=='__main__':
    main()
