"""Research only. The matched and stand-alone samples are kept separate."""
import csv
import json
from collections import defaultdict
from datetime import date,timedelta
from statistics import mean

H = 168
BTC, ETH = 'BTCUSDT','ETHUSDT'
MODES = ('short','btc','eth','pair')


class Gap(Exception):
    pass


def phase(x):
    return 'bull' if x>=.1 else 'bear' if x<=-.1 else 'sideways'


def filters(r,w):
    rates,oi = w[2:]
    known = [(t,v) for t,_,v in rates if t<-24]
    f = max(known) if known else None
    return dict(dom=float(r['dom'])>float(r['prior']) if r['dom'] and r['prior'] else None,
                rate=f[1]>=0 if f and -24-f[0]<=8 else None,
                oi=oi[1]>oi[0] if len(oi)==2 and None not in oi else None)


def exit_hour(w,days):
    q = w[0]
    if not q[0] or days<0:
        raise Gap('no entry')
    if q[H] and days>=7:
        return H
    valid = [i for i,p in enumerate(q) if p]
    if days>=7 or not valid or valid[-1]//24!=days or valid[-1]<1:
        raise Gap('unclear end')
    return valid[-1]


def leg(w,side,h):
    q,marks,rates,_ = w
    if not q[0] or not q[h]:
        raise Gap('execution')
    events = {t:(interval,v) for t,interval,v in rates}
    last = max((t for t in events if t<=0),default=None)
    if last is None or last<=-8:
        raise Gap('funding start')
    paid = 0
    def mark(px):
        ratio = px/q[0]
        return side*(ratio-1),.001*(1+ratio),paid
    path = [mark(q[0])]
    for k in range(1,h+1):
        m = marks[k]
        if not m:
            raise Gap('mark')
        if k in events:
            interval,rate = events[k]
            switch = events[last][0]!=interval and 0<k-last<interval and k%interval==0
            if k-last!=interval and not switch:
                raise Gap('irregular funding')
            paid += side*rate*m/q[0]
            last = k
        elif k-last>=8:
            raise Gap('funding gap')
        path.append(mark(m))
    future = min((k for k in events if k>h),default=None)
    if future and last<future-events[future][0]<=h:
        raise Gap('final interval')
    path.append(mark(q[h]))
    return path


def combine(short,hedge=None,weight=1):
    if hedge is None:
        hedge = [(0,0,0)]*len(short)
    path = []
    for a,b in zip(short,hedge,strict=True):
        gross,cost,paid = (1000*(weight*x+(1-weight)*y) for x,y in zip(a,b))
        path.append(gross-cost-paid)
    return dict(gross=gross,cost=cost,funding_paid=paid,net=path[-1],
                stress=gross-2*cost-paid,path=path,short_weight=weight)


def simulate(r,ws,standalone=False):
    a,b = r['weak'],r['strong']
    d = date.fromisoformat(r['day'])
    ha = exit_hour(ws[a],(date.fromisoformat(r['endweak'])-d).days)
    if standalone:
        return ha,{'short':combine(leg(ws[a],-1,ha))}
    hb = exit_hour(ws[b],(date.fromisoformat(r['endstrong'])-d).days)
    if not r['bw'] or not r['bs']:
        raise Gap('insufficient beta data')
    bw,bs = float(r['bw']),float(r['bs'])
    if min(bw,bs)<=0:
        raise Gap('nonpositive beta')
    h = min(ha,hb)
    short = leg(ws[a],-1,h)
    return h,dict(short=combine(short),btc=combine(short,leg(ws[BTC],1,h),.5),
                  eth=combine(short,leg(ws[ETH],1,h),.5),
                  pair=combine(short,leg(ws[b],1,h),bs/(bs+bw)))


def stats(rows):
    equity = peak = dd = 0
    for r in rows:
        for x in r['path']:
            peak = max(peak,equity+x)
            dd = max(dd,peak-equity-x)
        equity += r['net']
    def avg(field,trim=0):
        xs = sorted(r[field] for r in rows)
        return mean(xs[:len(xs)-trim]) if len(xs)>trim else None
    n = len(rows)
    net = avg('net')
    both = avg('stress',5)
    return dict(n=n,net=net,total=equity,dd=dd,breaches=sum(min(r['path'])<=-1000 for r in rows),
                worst_mark=min((min(r['path']) for r in rows),default=None),double=avg('stress'),ex5=avg('net',5),
                double_ex5=both,passed=n>=30 and net>0 and both>0)


def write(name,rows):
    with open(name+'.csv','w',newline='') as f:
        out = csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n')
        out.writeheader()
        for row in rows:
            out.writerow({k:f'{v:.8f}' if isinstance(v,float) else v for k,v in row.items()})


def main():
    with open('plan.csv') as f:
        plan = list(csv.DictReader(f))
    windows = defaultdict(dict)
    with open('windows.jsonl') as f:
        for day,c,*w in map(json.loads,f):
            assert c not in windows[day] and len(w[0])==len(w[1])==169
            windows[day][c] = w
    assert len(plan)==len(windows)==260
    with open('holes.csv') as f:
        from collections import Counter
        uncertain = Counter(x['day'] for x in csv.DictReader(f) if x['possible_top30']=='True')
    ledger,gaps,summary,effects = [],[],[],[]
    for r in plan:
        day = r['day']
        ws = windows[day]
        assert set(ws)=={r['weak'],r['strong'],BTC,ETH}
        v = filters(r,ws[r['weak']])
        for sample in ['matched','standalone']:
            info = dict(day=day,block=r['block'],sample=sample,regime=phase(float(r['btc30'])),
                        weak=r['weak'],strong=r['strong'])
            try:
                if uncertain[day]>1:
                    raise Gap('mass archive gap')
                h,results = simulate(r,ws,sample=='standalone')
            except Gap as exc:
                gaps.append(dict(**info,reason=str(exc)))
                continue
            for mode,result in results.items():
                ledger.append(dict(**info,mode=mode,hours=h,**v,selected=all(v.values()),**result))
    for sample in ('matched','standalone'):
        for block in ('early','late'):
            for mode in MODES if sample=='matched' else ('short',):
                key = dict(sample=sample,block=block,mode=mode)
                group = [r for r in ledger if all(r[k]==x for k,x in key.items())]
                for label in ('all','filtered'):
                    for regime in ('all','bull','bear','sideways'):
                        sub = [r for r in group if (label=='all' or r['selected'])
                               and (regime=='all' or r['regime']==regime)]
                        st = stats(sub)
                        if sample!='matched' or regime!='all':
                            st['passed']=''
                        summary.append(dict(**key,signal=label,regime=regime,**st))
                for factor in ('dom','rate','oi'):
                    for flag in (True,False):
                        st = stats([r for r in group if r[factor] is flag])
                        del st['passed']
                        effects.append(dict(**key,factor=factor,flag=flag,**st))
    write('ledger',[{k:v for k,v in r.items() if k!='path'} for r in ledger])
    write('summary',summary)
    write('effects',effects)
    write('gaps',gaps)


if __name__=='__main__':
    main()
