"""Frozen historical pair study #2304. Integer UTC hours, fills five minutes past hour."""
import csv
from collections import Counter
from datetime import date, timedelta
from functools import lru_cache
from statistics import mean

COINS = ('BTC','ETH','SOL','XRP')
RULES = ('strength','funding','rotation')
HORIZONS = (6,24,72,168)
EPOCH = date(1970,1,1)
BLOCKS = [('early',date(2021,12,1),date(2024,1,1)),
          ('late',date(2024,1,1),date(2026,12,1))]


class Gap(Exception):
    pass


def load():
    data = {}
    with open('prices.csv') as f:
        for r in csv.DictReader(f):
            d = date.fromisoformat(r['day'])
            t = (d-EPOCH).days*24
            assert (t,r['coin']) not in data
            for key in ('ref','enter','exit','share'):
                r[key] = float(r[key]) if r[key] else None
            r['marks'] = [float(v) if v else None for v in r['marks'].split('|')]
            assert len(r['marks'])==24
            rates = {}
            for x in r['rates'].split('|'):
                if not x:
                    continue
                stamp,hours,rate = x.split(':')
                h,sec = divmod(int(stamp),3600)
                assert sec==0 and t<=h<t+24 and h not in rates
                rates[h] = (int(hours),float(rate))
            r['rates'] = rates
            data[t,r['coin']] = r
    return data


def value(data,t,c,k):
    x = data.get((t,c),{}).get(k)
    if not x or x<=0:
        raise Gap(k+' '+c)
    return x


def beta(history):
    market = [r['BTC'] for r in history]
    center = mean(market)
    dev = [x-center for x in market]
    var = sum(x*x for x in dev)
    if not var:
        raise Gap('zero variance')
    out = {}
    for c in COINS:
        m = mean(r[c] for r in history)
        out[c] = sum(x*(r[c]-m) for x,r in zip(dev,history))/var
    return out


def estimate(data,t):
    history = []
    for j in range(75):
        k = t-24*j
        try:
            history.append({c:value(data,k,c,'ref')/value(data,k-24,c,'ref')-1 for c in COINS})
        except Gap:
            continue
        if len(history)==60:
            return beta(history)
    raise Gap('insufficient history')


def funding(data,t,c):
    prior = [(h,r) for h,(_,r) in data[t,c]['rates'].items() if h<t+20]
    if not prior or t+20-max(prior)[0]>8:
        raise Gap('missing signal rate '+c)
    return max(prior)[1]


def signal(data,t,rule):
    if rule=='funding':
        ranks = sorted((funding(data,t,c),c) for c in COINS)
        if ranks[0][0]==ranks[-1][0]:
            return None
        return ranks[0][1],ranks[-1][1]
    pool = COINS if rule=='strength' else COINS[1:]
    ranks = sorted((value(data,t,c,'ref')/value(data,t-168,c,'ref'),c) for c in pool)
    if ranks[0][0]==ranks[-1][0]:
        return None
    if rule=='strength':
        return ranks[-1][1],ranks[0][1]
    assert rule=='rotation'
    delta = value(data,t-48,'BTC','share')-value(data,t-216,'BTC','share')
    if delta==0:
        return None
    a,b = ('BTC',ranks[0][1]) if delta>0 else (ranks[-1][1],'BTC')
    return (a,b) if funding(data,t,a)<=funding(data,t,b) else None


def schedule(first,end,h):
    d = first
    while d+timedelta(days=(20+h)//24)<end:
        yield d
        d += timedelta(days=max(1,h//24))


def weight(a,b):
    if min(a,b)<=0:
        raise Gap('nonpositive beta')
    return b/(a+b)


def leg(data,t,c,s,h):
    start = t+20
    end = start+h
    entry = value(data,t,c,'enter')
    exit_price = value(data,end-end%24,c,'exit' if h==6 else 'enter')
    history = {}
    for day in range(t,end+1,24):
        history.update(data[day,c]['rates'])
    last = max((x for x in history if x<=start),default=None)
    if last is None or start-last>=8:
        raise Gap('initial funding '+c)
    paid = 0
    path = []
    def mark(px):
        ratio = px/entry
        return s*(ratio-1),.001*(1+ratio),paid
    path.append(mark(entry))
    for k in range(start+1,end+1):
        p = data[k-k%24,c]['marks'][k%24]
        if not p:
            raise Gap('mark '+c)
        if k in history:
            interval,rate = history[k]
            if k-last!=interval:
                raise Gap('irregular funding '+c)
            paid += s*rate*p/entry
            last = k
        elif k-last>=8:
            raise Gap('funding gap '+c)
        path.append(mark(p))
    # Audit coverage only. No rate after the exit is charged or used by signals.
    following = {**history, **data.get((end-end%24+24,c),{}).get('rates',{})}
    next_hour = min((k for k in following if k>end),default=None)
    if next_hour is not None:
        implied = next_hour-following[next_hour][0]
        if last<implied<=end:
            raise Gap('unclear final funding '+c)
    path.append(mark(exit_price))
    return path


def pair(long_leg,short_leg,w):
    a,b = 1000*w,1000*(1-w)
    path = []
    for left,right in zip(long_leg,short_leg,strict=True):
        gross,cost,paid = (a*l+b*r for l,r in zip(left,right))
        path.append(gross-cost-paid)
    return path,dict(gross=gross,cost=cost,funding_paid=paid,net=path[-1],
                     stress=gross-2*cost-paid,long_net=a*(left[0]-left[1]-left[2]),
                     short_net=b*(right[0]-right[1]-right[2]))


def drawdown(paths):
    realized = peak = dd = 0
    for series in paths:
        for pnl in series:
            peak = max(peak,realized+pnl)
            dd = max(dd,peak-realized-pnl)
        realized += series[-1]
    return dd


def stats(trades,paths):
    def avg(field,trim=0):
        xs = sorted(r[field] for r in trades)
        return mean(xs[:len(xs)-trim]) if len(xs)>trim else None
    n = len(trades)
    net = avg('net')
    both = avg('stress',5)
    return dict(n=n,net=net,total=sum(r['net'] for r in trades),dd=drawdown(paths),
                double=avg('stress'),ex5=avg('net',5),double_ex5=both,
                mean_cost=avg('cost'),mean_funding_paid=avg('funding_paid'),
                mean_abs_beta=mean(abs(r['residual_beta']) for r in trades) if n else None,
                passed_block=n>=30 and net>0 and both>0)


def write(name,rows):
    with open(name+'.csv','w',newline='') as f:
        out = csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n')
        out.writeheader()
        for row in rows:
            out.writerow({k:f'{v:.8f}' if isinstance(v,float) else v for k,v in row.items()})


def main():
    data = load()
    betas = lru_cache(None)(lambda t:estimate(data,t))
    ledger,summary,gaps = [],[],[]
    for block,first,end in BLOCKS:
        for rule in RULES:
            for h in HORIZONS:
                key = dict(block=block,rule=rule,h=h)
                trades,paths = [[],[]],[[],[]]
                skipped = Counter()
                for d in schedule(first,end,h):
                    t = (d-EPOCH).days*24
                    try:
                        pick = signal(data,t,rule)
                        if not pick:
                            skipped['no_signal']+=1
                            continue
                        a,b = pick
                        coefs = betas(t)
                        w = weight(coefs[a],coefs[b])
                        long_leg = leg(data,t,a,1,h)
                        short_leg = leg(data,t,b,-1,h)
                    except Gap as error:
                        gaps.append(dict(**key,day=d,reason=str(error)))
                        skipped['gap']+=1
                        continue
                    for idx,(mode,portion) in enumerate([('equal',.5),('beta',w)]):
                        path,result = pair(long_leg,short_leg,portion)
                        row = dict(**key,mode=mode,day=d,long=a,short=b,long_weight=portion,
                                   beta_long=coefs[a],beta_short=coefs[b],
                                   residual_beta=portion*coefs[a]-(1-portion)*coefs[b],**result)
                        ledger.append(row)
                        trades[idx].append(row)
                        paths[idx].append(path)
                for idx,mode in enumerate(('equal','beta')):
                    summary.append(dict(**key,mode=mode,**stats(trades[idx],paths[idx]),
                                        gaps=skipped['gap'],no_signal=skipped['no_signal']))
    write('ledger',ledger)
    write('summary',summary)
    write('gaps',gaps)


if __name__=='__main__':
    main()
