"""Reproducible spot simulation. No execution connections."""
from signals270 import *
from statistics import mean,median
from collections import Counter
import json,hashlib


def net(entry,exit_price,bp):
    f = bp/10000
    return exit_price*(1-f)/(entry*(1+f))-1


def account(d,trades,bp,lag,benchmark=False):
    fee = bp/10000
    free = BEGIN
    equity = 1000.
    costs = 0.
    curve,returns = [],[]
    for t,(key,_) in trades.items():
        i = t+lag
        if i<free or i+7>=len(DAYS):
            raise ValueError('trade calendar')
        curve.extend([equity]*(i-free))
        bars = d['BTC' if benchmark else key]
        entry,exit_price = bars[i][0],bars[i+7][0]
        qty = equity/(entry*(1+fee))
        curve.extend(qty*bar[3] for bar in bars[i:i+7])
        costs += qty*(entry+exit_price)*fee
        equity = qty*exit_price*(1-fee)
        returns.append(net(entry,exit_price,bp))
        free = i+7
    curve.extend([equity]*(len(DAYS)-free))
    if not math.isclose(equity,1000*math.prod(1+x for x in returns)):
        raise ValueError('net mismatch')
    prev = peak = 1000.
    dd = 0.
    years = {}
    for day,v in zip(DAYS[BEGIN:],curve,strict=True):
        peak = max(peak,v)
        dd = min(dd,v/peak-1)
        if day.month==12 and day.day==31:
            years[str(day.year)] = round(100*(v/prev-1),3)
            prev = v
    best = sorted([x for x in returns if x>0],reverse=True)[:3]
    return dict(end=round(equity,2),dd_pct=round(100*dd,3),cost=round(costs,2),
                wins=sum(x>0 for x in returns),years=years,
                without_top3=round(equity/math.prod(1+x for x in best),2)),curve


def breakout(bars,t,h):
    return next((j+1 for j in range(7) if bars[t+j][3]>h),None)


def diagnostics(d,t,k,f):
    a,b = d[k],d['BTC']
    ret = a[t+7][0]/a[t][0]-1
    btc = b[t+7][0]/b[t][0]-1
    return dict(entry=a[t][0],exit=a[t+7][0],net7=net(a[t][0],a[t+7][0],7),
                btc=btc,gross=ret,beat=int(ret>0 and ret>btc),
                breakout_day=breakout(a,t,f['high']),pre=int(a[t-1][3]<=f['high']))


def summary(rows):
    before = [r for r in rows if r['pre']]
    leads = [r['breakout_day'] for r in before if r['breakout_day']]
    switch = [r for r in rows if r['switch']]
    return dict(n=len(rows),pre=len(before),hits=len(leads),misses=len(before)-len(leads),
                median_days=median(leads) if leads else None,
                beat=sum(r['beat'] for r in rows),
                switches=len(switch),switch_wins=sum(r['beat'] for r in switch),
                mean_excess_pp=round(100*mean(r['gross']-r['btc'] for r in rows),4) if rows else None,
                coins=Counter(r['coin'] for r in rows))


def verify_sources(d):
    ref = json.loads(Path('../ttf180/results.json').read_text())['sha256']
    checks = {}
    for k in COINS:
        path = Path('data',k+'.csv')
        if hashlib.sha256(path.read_bytes()).hexdigest()!=ref[str(path)]:
            raise ValueError('reference digest '+k)
        with path.open() as file:
            old = {r[0]:(float(r[1]),float(r[2])) for r in csv.reader(file)}
        checks[k] = sum((r[0],r[3])!=old[str(day)] for day,r in zip(DAYS,d[k],strict=True))
    return checks


def main():
    d = collect()
    report = {'price_differences':verify_sources(d)}
    ledger,curves = [],{}
    for panel,coins in PANELS.items():
        picks = signals(d,coins)
        block = report[panel] = {}
        oi = get_oi(jobs_for(entries(picks['accum'])))
        for stage,choices in picks.items():
            trades = entries(choices)
            rows = []
            for t,(k,f) in trades.items():
                flags = diagnostics(d,t,k,f)
                change = None
                if stage=='accum':
                    past,current = oi[k,DAYS[t-9]],oi[k,DAYS[t-2]]
                    if past and current:
                        change = current/past-1
                rows.append(dict(panel=panel,stage=stage,day=str(DAYS[t]),coin=k,
                                 switch=int(choices.get(t-1,(None,))[0]!=k),
                                 **f,**flags,oi_change=change))
            ledger.extend(rows)
            out = block[stage] = dict(signals=len(choices),**summary(rows))
            if stage=='accum':
                out['oi'] = {name:summary([r for r in rows if r['oi_change'] is not None
                                          and (r['oi_change']>0)==up]) for name,up in [('up',True),('flat_down',False)]}
                out['missing_oi'] = sum(r['oi_change'] is None for r in rows)
            for bp,lag in [(7,0),(21,0),(21,1)]:
                label = f'bp{bp}_lag{lag}'
                out[label] = {}
                for kind in ('coin','btc'):
                    r,curve = account(d,trades,bp,lag,kind=='btc')
                    out[label][kind] = r
                    if bp==7:
                        curves[panel+'_'+stage+'_'+kind] = curve
    with open('trades.csv','w') as f:
        writer = csv.DictWriter(f,fieldnames=ledger[0],lineterminator='\n')
        writer.writeheader()
        writer.writerows(ledger)
    with open('daily.csv','w') as f:
        writer = csv.writer(f,lineterminator='\n')
        writer.writerow(['date',*curves])
        for j,day in enumerate(DAYS[BEGIN:]):
            writer.writerow([day,*[round(c[j],7) for c in curves.values()]])
    report['hashes'] = {p:hashlib.sha256(Path(p).read_bytes()).hexdigest() for p in ('trades.csv','daily.csv')}
    report['data_hashes'] = {k:hashlib.sha256(json.dumps(bars).encode()).hexdigest() for k,bars in d.items()}
    Path('results.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')


if __name__=='__main__':
    main()
