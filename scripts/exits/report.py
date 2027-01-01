"""Minute replay #2296. Prices are transformed to signed, favourable coordinates."""
import csv
import json
from collections import defaultdict
from statistics import mean

MODES = ('240','15','60','half','be','trail','atr','half_be')


def atr(b, i):
    return mean(max(b[j][1], b[j-1][3])-min(b[j][2], b[j-1][3])
                for j in range(i-13,i+1))


def replay(r, b, mode):
    assert mode in MODES and len(b)==256
    s = int(r['direction'])
    entry = b[15][0]
    units = 1000/entry
    start = s*entry
    best = start
    stop = None
    left = 1
    fills = []
    ft = int(r['funding_time'])-int(r['time'])

    def close(minute, px, share):
        gross = s*units*(px-entry)
        cost = .001*units*(entry+px)
        paid = float(r['funding_paid']) if ft<=minute*60 else 0
        return [share*x for x in (gross,cost,paid)]

    horizon = int(mode) if mode.isdecimal() else 240
    for m in range(horizon):
        i = 15+m
        o,h,l,c = b[i]
        if stop is not None and min(s*l,s*h)<=stop:
            # At the open, an already triggered stop has priority.
            fills.append((m,s*min(s*o,stop),left,'stop'))
            break
        best = max(best,s*h,s*l)
        if mode=='atr':
            candidate = best-3*atr(b,i)
            stop = candidate if stop is None else max(stop,candidate)
        if best-start>=entry*.01-1e-10:
            if mode in ('be','half_be'):
                stop = start+.002*entry
            if mode=='trail':
                stop = best-.0075*abs(best)
        if m==59 and mode in ('half','half_be'):
            g,k,f = close(60,c,1)
            px = b[i+1][0]
            if g-k-f>0 and (stop is None or s*px>stop):
                fills.append((60,px,.5,'half'))
                left = .5
    else:
        fills.append((horizon,b[15+horizon][0],left,'time'))
    gross,cost,paid = map(sum,zip(*(close(t,p,q) for t,p,q,_ in fills)))
    return dict(mode=mode,legs='|'.join(f'{why}@{t}:{p}x{q}' for t,p,q,why in fills),
                gross=gross,cost=cost,funding=paid,net=gross-cost-paid,stress=gross-2*cost-paid)


def stats(rows):
    equity = peak = dd = 0
    for r in rows:
        equity += r['net']
        peak = max(peak,equity)
        dd = max(dd,peak-equity)
    def avg(k,trim=0):
        return mean(sorted(r[k] for r in rows)[:len(rows)-trim])
    nlong = sum(r['direction']==1 for r in rows)
    return dict(n=len(rows),long=nlong,short=len(rows)-nlong,net=avg('net'),total=equity,
                dd=dd,double=avg('stress'),ex5=avg('net',5),double_ex5=avg('stress',5))


def write(path,rows):
    with open(path,'w',newline='') as f:
        out = csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n')
        out.writeheader()
        for row in rows:
            out.writerow({k:f'{v:.8f}' if isinstance(v,float) else v for k,v in row.items()})


def main():
    with open('bars.jsonl') as f:
        windows = {(d,c):b for d,c,b in map(json.loads,f)}
    with open('entries.csv') as f:
        entries = sorted(csv.DictReader(f),key=lambda r:r['day'])
    assert len(entries)==226 and set(windows)=={(r['day'],r['coin']) for r in entries}
    ledger, paths, summary = [], [], []
    groups = defaultdict(list)
    for r in entries:
        day,coin,rule,period = (r[k] for k in ('day','coin','rule','period'))
        b = windows[day,coin]
        assert all(b[15+m][0]==float(r[k]) for m,k in zip((0,15,60,240),('entry','p15','p60','p240')))
        s = int(r['direction'])
        info = dict(day=day,coin=coin,rule=rule,period=period,direction=s)
        swings = [s*1000*(p-b[15][0])/b[15][0] for bar in b[15:255] for p in bar[1:3]]
        for mode in MODES:
            result = replay(r,b,mode)
            if mode=='240':
                assert abs(result['net']-float(r['net']))<1e-7
                paths.append(dict(**info,mfe=max(swings),mae=min(swings),
                                  gross=result['gross'],giveback=max(swings)-result['gross']))
            row = dict(**info,**result)
            ledger.append(row)
            groups[coin,rule,period,mode].append(row)
    for (coin,rule,period,mode),rows in sorted(groups.items()):
        assert len(set(r['day'] for r in rows))==len(rows)
        st = stats(rows)
        base = stats(groups[coin,rule,period,'240'])
        passed = (min(st['long'],st['short'])>=10 and st['double_ex5']>0
                  and st['net']>base['net'] and st['dd']<=base['dd'])
        summary.append(dict(coin=coin,rule=rule,period=period,mode=mode,**st,passed=passed))
    assert len(summary)==64
    write('ledger.csv',ledger)
    write('paths.csv',paths)
    write('summary.csv',summary)


if __name__=='__main__':
    main()
