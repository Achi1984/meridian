"""One fixed filter, no fitting. Missing votes do not count as support."""
import csv
import json
from collections import defaultdict
from statistics import mean, pstdev

FACTORS = ('phase','volatility','volume','oi','funding','dominance','us')
MODES = ('240','trail','adaptive')


def votes(r):
    s = r['side']
    t = r['t']
    assert s in (-1,1) and r['session']<r['day'] and r['ft']<t-960
    assert r['dt']+172800<=t-60
    c,v = r['closes'],r['volumes']
    assert len(c)==45 and len(v)==30
    returns = [b/a-1 for a,b in zip(c[-31:-1],c[-30:])]
    sma = mean(c[-30:])
    oi = r['oi']
    dom = r['dominance']
    relative = s if r['coin']=='BTCUSDT' else -s
    return dict(phase=s*(c[-1]-sma)>0 and s*(sma-mean(c[:30]))>0,
                volatility=pstdev(returns[15:])>pstdev(returns[:15]),
                volume=sum(v[15:])>sum(v[:15]),
                oi=None if None in oi else oi[1]>oi[0],
                funding=s*r['rate']<=0,
                dominance=relative*(dom[1]-dom[0])>0,
                us=all(s*(b-a)>0 for a,b in [r['spy'],r['qqq']]))


def select(v):
    return sum(x is True for x in v.values())>=4


def avg(rows,field='net',trim=0):
    xs = sorted(r[field] for r in rows)
    return mean(xs[:len(xs)-trim]) if len(xs)>trim else None


def stats(rows):
    equity = peak = dd = 0
    for r in sorted(rows,key=lambda x:x['day']):
        equity += r['net']
        peak = max(peak,equity)
        dd = max(dd,peak-equity)
    longs = sum(r['side']==1 for r in rows)
    return dict(n=len(rows),long=longs,short=len(rows)-longs,net=avg(rows),total=equity,
                dd=dd,double=avg(rows,'stress'),ex5=avg(rows,'net',5),
                double_ex5=avg(rows,'stress',5))


def passes(st,base):
    return (min(st['long'],st['short'])>=10 and st['double_ex5']>0
            and st['total']>base['total'] and st['dd']<=base['dd'])


def describe(rows,k):
    available = [r for r in rows if r[k] is not None]
    yes = [r for r in available if r[k]]
    no = [r for r in available if not r[k]]
    def share(win):
        sample = [r[k] for r in available if (r['net']>0)==win]
        return 100*mean(sample) if sample else None
    return dict(factor=k,missing=len(rows)-len(available),yes=len(yes),no=len(no),
                pct_winners=share(True),pct_others=share(False),net_yes=avg(yes),net_no=avg(no))


def write(path,rows):
    with open(path,'w',newline='') as f:
        out = csv.DictWriter(f, fieldnames=rows[0],lineterminator='\n')
        out.writeheader()
        for row in rows:
            out.writerow({k:f'{v:.8f}' if isinstance(v,float) else v for k,v in row.items()})


def main():
    with open('features.jsonl') as f:
        features = list(map(json.loads,f))
    decisions = {}
    for r in features:
        v = votes(r)
        decisions[r['day'],r['coin']] = dict(day=r['day'],coin=r['coin'],period=r['period'],
                                              side=r['side'],**v,selected=select(v))
    assert len(decisions)==len(features)==121
    write('decisions.csv',list(decisions.values()))
    groups = defaultdict(list)
    with open('outcomes.csv') as f:
        outcomes = list(csv.DictReader(f))
    assert len(outcomes)==363
    assert {(r['day'],r['coin'],r['mode']) for r in outcomes}=={(*key,m) for key in decisions for m in MODES}
    for o in outcomes:
        r = decisions[o['day'],o['coin']]
        assert r['side']==int(o['direction'])
        groups[o['coin'],r['period'],o['mode']].append(dict(**r,net=float(o['net']),stress=float(o['stress'])))
    summary, effects, splits = [], [], []
    for (coin,period,mode),rows in sorted(groups.items()):
        key = dict(coin=coin,period=period,mode=mode)
        base = stats(rows)
        st = stats([r for r in rows if r['selected']])
        summary.append(dict(**key,filter='all',**base,passed_period=''))
        summary.append(dict(**key,filter='4of7',**st,passed_period=passes(st,base)))
        effects.extend(dict(**key,**describe(rows,k)) for k in FACTORS)
        for k in FACTORS:
            for flag in (True,False):
                subset = [r for r in rows if r[k] is flag]
                if subset:
                    splits.append(dict(**key,factor=k,support=flag,**stats(subset)))
    write('splits.csv',splits)
    write('summary.csv',summary)
    write('effects.csv',effects)


if __name__=='__main__':
    main()
