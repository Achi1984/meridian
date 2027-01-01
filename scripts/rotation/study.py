"""#2302. UTC only. No account interfaces. No fitting."""
import csv
import math
from collections import defaultdict
from datetime import date, timedelta
from statistics import mean

COINS = ('BTC','ETH','SOL','XRP')
FACTORS = ('dom','ratio','strength','stable','interest','funding')
FIRST = date(2021,12,1)
LAST = date(2026,11,29)


class Gap(Exception):
    pass


def number(row,key):
    if not row.get(key):
        raise Gap(key)
    value = float(row[key])
    if not (math.isfinite(value) and value>0):
        raise Gap(key)
    return value


def rates(row,coin):
    result = []
    for item in row[coin+'_rates'].split('|'):
        if item:
            stamp,hours,rate = item.split(':')
            result.append((int(stamp),int(hours),float(rate)))
    return sorted(result)


def features(data,d,coin):
    now = data[d]
    old = data[d-timedelta(days=7)]
    a,b = (data[d-timedelta(days=n)] for n in (2,9))
    ret = {k:number(now,k+'_ref')/number(old,k+'_ref') for k in COINS}
    sign = 1 if coin=='BTC' else -1
    prior = data[d-timedelta(days=1)]
    cutoff = (d-date(1970,1,1)).days*86400+72000
    before = [x for x in rates(now,coin) if x[0]<cutoff]
    if not before or cutoff-before[-1][0]>28800:
        raise Gap('funding signal')
    return dict(share=sign*(number(a,'share')-number(b,'share')),
                proxy=sign*(number(a,'proxy')-number(b,'proxy')),
                ratio=-sign*(ret['ETH']-ret['BTC']),
                strength=ret[coin]-mean(v for k,v in ret.items() if k!=coin),
                stable=number(a,'stable')-number(b,'stable'),
                interest=number(now,coin+'_oi')-number(prior,coin+'_oi'),
                funding=-before[-1][2])


def votes(f,side,source):
    out = []
    for k in FACTORS:
        x = f[source if k=='dom' else k]
        out.append(x>0 if k=='interest' else (x*side>=0 if k=='funding' else x*side>0))
    return ''.join('1' if x else '0' for x in out)


def outcome(data,d,coin):
    now,after = data[d],data[d+timedelta(days=1)]
    midnight = (d-date(1970,1,1)).days*86400+86400
    enter = number(now,coin+'_enter')
    exit_price = number(after,coin+'_exit')
    events = rates(now,coin)+rates(after,coin)
    start,end = midnight-14100,midnight+7500
    before = [x for x in events if x[0]<=start]
    inside = [x for x in events if start<x[0]<=end]
    later = [x for x in events if x[0]>end]
    if not before or not later:
        raise Gap('funding coverage')
    span = [before[-1],*inside,later[0]]
    if any(b[0]-a[0]!=3600*b[1] or b[1]<=0 for a,b in zip(span,span[1:])):
        raise Gap('funding schedule')
    units = 1000/enter
    paid = 0
    for stamp,_,rate in inside:
        key = {-7200:'mark22',0:'mark',7200:'mark02'}.get(stamp-midnight)
        if not key:
            raise Gap('funding time')
        paid += units*number(now if stamp<midnight else after,coin+'_'+key)*rate
    return units*(exit_price-enter),.001*units*(enter+exit_price),paid


def stats(rows):
    total = peak = dd = 0
    for r in rows:
        total += r['net']
        peak = max(peak,total)
        dd = max(dd,peak-total)
    def avg(field,trim=0):
        xs = sorted(r[field] for r in rows)
        return mean(xs[:len(xs)-trim]) if len(xs)>trim else None
    return dict(n=len(rows),net=avg('net'),total=total,dd=dd,double=avg('stress'),
                ex5=avg('net',5),double_ex5=avg('stress',5))


def passed(s,base):
    return (s['n']>=30 and s['net']>0 and s['double_ex5']>0
            and s['total']>base['total'] and s['dd']<=base['dd'])


def write(name,rows):
    with open(name+'.csv','w',newline='') as f:
        out = csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n')
        out.writeheader()
        for row in rows:
            out.writerow({k:f'{v:.8f}' if isinstance(v,float) else v for k,v in row.items()})


def main():
    with open('daily.csv') as f:
        data = {date.fromisoformat(r['day']):r for r in csv.DictReader(f)}
    with open('calendar.csv') as f:
        news = {date.fromisoformat(r['day']) for r in csv.DictReader(f) if r['kind'] in ('CPI','FED','NFP')}
    groups = defaultdict(list)
    ledger,summary,compare,gaps,effects = [],[],[],[],[]
    for i in range((LAST-FIRST).days+1):
        d = FIRST+timedelta(days=i)
        block = 'early' if d.year<2024 else 'late'
        event = 'event' if d in news else 'other'
        for coin in COINS:
            try:
                f = features(data,d,coin)
                gross,cost,paid = outcome(data,d,coin)
            except Gap as error:
                gaps.append(dict(day=d,coin=coin,reason=str(error)))
                continue
            for side in (1,-1):
                row = dict(day=d,coin=coin,block=block,event=event,side=side,
                           share=votes(f,side,'share'),proxy=votes(f,side,'proxy'),
                           gross=side*gross,cost=cost,funding_paid=side*paid,
                           net=side*(gross-paid)-cost,stress=side*(gross-paid)-2*cost)
                groups[coin,block,event,side].append(row)
                ledger.append(row)
    for (coin,block,event,side),rows in sorted(groups.items()):
        key = dict(coin=coin,block=block,event=event,side=side)
        base = stats(rows)
        summary.append(dict(**key,source='all',**base,passed_block=''))
        for source in ('share','proxy'):
            selection = [r for r in rows if r[source].count('1')>=4]
            st = stats(selection)
            summary.append(dict(**key,source=source,**st,passed_block=passed(st,base)))
        compare.append(dict(**key,n=len(rows),
                            changed_vote=sum(r['share'][0]!=r['proxy'][0] for r in rows),
                            changed_entry=sum((r['share'].count('1')>=4)!=(r['proxy'].count('1')>=4) for r in rows)))
        for j,k in enumerate(FACTORS):
            yes = [r for r in rows if r['share'][j]=='1']
            no = [r for r in rows if r['share'][j]=='0']
            effects.append(dict(**key,factor=k,yes=len(yes),no=len(no),
                                mean_yes=stats(yes)['net'],mean_no=stats(no)['net']))
    assert len(groups)==32 and len(ledger)//2+len(gaps)==4*((LAST-FIRST).days+1)
    write('ledger',ledger)
    write('summary',summary)
    write('compare',compare)
    write('effects',effects)
    write('gaps',gaps or [dict(day='',coin='',reason='none')])


if __name__=='__main__':
    main()
