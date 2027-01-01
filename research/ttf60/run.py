"""Fixed protocol #3813. Run in research/ttf60, with ../ttf30 present."""
import csv, hashlib, json, math, sys
from pathlib import Path
from statistics import mean
from datetime import datetime, timezone
from collections import Counter
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'ttf30'))
from study import panel, signal, targets, rebalance, COINS, MON, START, DAYS

END = len(DAYS)
MODES = ['base','cross','div','atr','skip','half','joint']


def atr(rows,hl,i):
    if i<14:
        raise ValueError('ATR warmup')
    return mean(max(hl[j][0],rows[j-1][1])-min(hl[j][1],rows[j-1][1])
                for j in range(i-13,i+1))


def prepare(d):
    ranges = {}
    for k in COINS:
        bars = list(csv.reader(Path('data',k+'.hl').read_text().splitlines()))
        if [r[0] for r in bars]!=list(map(str,DAYS)):
            raise ValueError(k)
        hl = [(float(h),float(l)) for _,h,l in bars]
        for (h,l),(o,c,_) in zip(hl,d[k]):
            if not 0<l<=min(o,c)<=max(o,c)<=h<math.inf:
                raise ValueError((k,h,l,o,c))
        ranges[k] = [atr(d[k],hl,i) if i>=14 else None for i in range(END)]
    sig = {i:signal(d,i) for i in range(START-8,END)}
    btc = [r[1] for r in d['BTC']]
    above = lambda j: btc[j]>=(mean(btc[j-19:j+1]))
    flags = {i:(above(i-2) and not above(i-1),
                btc[i-1]>btc[i-8] and sig[i][1]<sig[i-7][1]) for i in range(START,END)}
    return ranges,sig,flags


def summary(curve,cost):
    peak = prev = 1000.
    years = {}
    dd = 0.
    for day,v in zip(DAYS[START:],curve,strict=True):
        if not math.isfinite(v) or v<=0:
            raise ValueError(day)
        peak = max(peak,v)
        dd = min(dd,v/peak-1)
        if day.month==12 and day.day==31:
            years[str(day.year)] = round(100*(v/prev-1),3)
            prev = v
    return dict(end=round(curve[-1],2),dd=round(dd*100,3),cost=round(cost,2),years=years)


def long_run(d,inputs,mode,bp,lag):
    ranges,sig,flags = inputs
    fee = bp/10000
    units = dict.fromkeys(COINS,0.)
    cash,cost = 1000.,0.
    curve,weekly,events = [],[],Counter()
    entry,high,stop = {},{},{}
    reduced = False
    for i in range(START,END):
        t = i-lag
        op = {k:d[k][i][0] for k in COINS}
        old = {k:u*op[k] for k,u in units.items()}
        if t in MON:
            weekly.append(cash+sum(old.values()))
            w = targets(sig[t],'full')
            if mode in ('skip','joint') and sig[t][0]=='recovery':
                w = {}
            if mode=='half':
                w = {k:f/2 for k,f in w.items()}
            net,turn = rebalance(old,cash,w,fee)
            cost += turn*fee
            cash = net*(1-sum(w.values()))
            for k in COINS:
                units[k] = net*w.get(k,0)/op[k]
                entry[k],high[k],stop[k] = op[k],0.,0.
            reduced = False
        elif t>=START and any(units.values()):
            cross,div = flags[t]
            for k,u in units.items():
                if not u:
                    continue
                close = d[k][t-1][1]
                # Delayed entry must already have occurred at the observation.
                if t-1>=last_open:
                    high[k] = max(high[k],close)
                    if high[k]>entry[k]:
                        stop[k] = max(stop[k],high[k]-3*ranges[k][t-1])
                if cross and mode in ('cross','joint'):
                    reason,f = 'cross',1
                elif close<=stop[k] and mode in ('atr','joint'):
                    reason,f = 'atr',1
                elif div and not reduced and mode in ('div','joint'):
                    reason,f = 'div',.5
                else:
                    continue
                events[reason] += 1
                cost += old[k]*f*fee
                cash += old[k]*f*(1-fee)
                units[k] *= 1-f
            reduced |= div
        if t in MON:
            last_open = i
        value = sum(u*d[k][i][1] for k,u in units.items())
        if i==END-1:
            cost += value*fee
            value *= 1-fee
        curve.append(cash+value)
    weekly.append(curve[-1])
    return dict(**summary(curve,cost),sales=dict(events)),[b/a-1 for a,b in zip(weekly,weekly[1:])],curve


def impact(base,trial):
    diff = [100*(r-b) for b,r in zip(base,trial,strict=True)]
    return dict(better=sum(x>1e-8 for x in diff),worse=sum(x<-1e-8 for x in diff),
                positive_delta_pp=round(sum(x for x in diff if x>0),3),
                negative_delta_pp=round(-sum(x for x in diff if x<0),3),
                avoided_loss_pp=round(100*sum(max(0,min(r,0)-b) for b,r in zip(base,trial) if b<0),3),
                foregone_gain_pp=round(100*sum(max(0,b-max(0,r)) for b,r in zip(base,trial) if b>0),3),
                missed_winners=sum(b>0 and x<-1e-8 for b,x in zip(base,diff)))


def futures_data():
    start = 1640995200000
    slot = 28800000
    n = END-START
    def read(name):
        with open('data/'+name+'.csv') as f:
            return [(int(t),float(a),float(b)) for t,a,b in csv.reader(f)]
    bars,marks,rates = map(read,('klines','markPriceKlines','fundingRate'))
    if len(bars)!=n or len(rates)!=3*n or len(marks)!=3*n:
        raise ValueError('incomplete futures calendar')
    if any(t!=start+j*3*slot or not 0<min(o,c)<=max(o,c)<math.inf
           for j,(t,o,c) in enumerate(bars)):
        raise ValueError('futures prices')
    payments = []
    for j,((t,interval,rate),(tm,price,_)) in enumerate(zip(rates,marks)):
        if not (tm==start+j*slot and 0<=t-tm<1000 and interval==8 and
                0<price<math.inf and math.isfinite(rate)):
            raise ValueError('funding alignment')
        payments.append(price*rate)
    return bars,payments


def short_run(d,sig,market,bp,lag):
    bars,payments = market
    fee = bp/10000
    cash,qty,entry,fees,funding = 1000.,0.,0.,0.,0.
    trades = 0
    curve = []
    for j,(_,op,close) in enumerate(bars):
        t = START+j-lag
        # Settlement at 00 UTC is assigned to the outgoing position.
        paid = qty*payments[3*j]
        funding += paid
        cash += paid
        if t in MON:
            cash += qty*(entry-op)-qty*op*fee
            fees += qty*op*fee
            qty = 0.
            prices = [r[1] for r in d['BTC'][t-200:t]]
            if sig[t][0]=='cash' and prices[-1]<mean(prices[-50:])<mean(prices):
                entry = op
                qty = cash*.5/op
                cash -= qty*op*fee
                fees += qty*op*fee
                trades += 1
        paid = qty*sum(payments[3*j+1:3*j+3])
        funding += paid
        cash += paid
        v = cash+qty*(entry-close)
        if j==len(bars)-1:
            v -= qty*close*fee
            fees += qty*close*fee
        curve.append(v)
    return dict(**summary(curve,fees),funding=round(funding,3),trades=trades)


def main():
    d = panel()
    old = json.loads(Path('../ttf30/report.json').read_text())
    for k in COINS:
        if old['sha256'][k+'.csv']!=hashlib.sha256(Path('data',k+'.csv').read_bytes()).hexdigest():
            raise ValueError('spot revision')
    inputs = prepare(d)
    market = futures_data()
    phases = [inputs[1][i][0] for i in MON]
    recovery = [j for j,p in enumerate(phases) if p=='recovery' and j+4<len(phases)]
    report = dict(recovery=len(recovery),bull4=sum('bull' in phases[j+1:j+5] for j in recovery))
    report['hashes'] = {p.name:hashlib.sha256(p.read_bytes()).hexdigest()
                        for p in sorted(Path('data').iterdir()) if p.suffix in ('.hl','.csv')}
    daily = {}
    for bp,lag in [(7,0),(14,0),(14,1)]:
        key = f'{bp}bp_lag{lag}'
        block = report[key] = {}
        for m in MODES:
            r,w,c = long_run(d,inputs,m,bp,lag)
            if m=='base':
                base = w
                original = old['fullTuesday14' if lag else 'full'+str(bp)]
                if any(r[k]!=original[k] for k in ('end','years','cost')) or r['dd']!=original['dd_pct']:
                    raise ValueError('replication')
            block[m] = dict(**r,impact=impact(base,w))
            if bp==7:
                daily[m] = c
        block['short'] = short_run(d,inputs[1],market,bp,lag)
    Path('results.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')
    with open('daily.csv','w') as f:
        writer = csv.writer(f,lineterminator='\n')
        writer.writerow(['date',*daily])
        for j,day in enumerate(DAYS[START:]):
            writer.writerow([day,*[round(c[j],6) for c in daily.values()]])


if __name__=='__main__':
    main()
