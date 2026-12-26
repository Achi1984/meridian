"""M19.131–135. No data acquisition or order interfaces."""
import csv
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
import math
import sys
import switch130
from history import guard,M
from portfolio120 import DAY,write
from weeks import summarize,top5,weekly

GATES=('exhaustion','oi','breadth')


def flags(v0,b0,v1,b1,r,oi0,oi1,prev,now):
    if len(prev)!=5 or len(now)!=5:
        raise ValueError('breadth')
    if any(type(x) not in (int,float) or not math.isfinite(x)
           for x in (v0,b0,v1,b1,r,*prev,*now,*[x for x in (oi0,oi1) if x is not None])):
        raise ValueError('number')
    if (min(v0,v1)<=0 or not (0<=b0<=v0 and 0<=b1<=v1)
        or any(x is not None and x<=0 for x in (oi0,oi1))):
        raise ValueError('range')
    count=sum(x>0 for x in now)
    return (b0/v0<.5 and v1-b1<v0-b0 and b1/v1>b0/v0,
            None if None in (oi0,oi1) else r>0 and oi1<oi0,
            count>=3 and count>sum(x>0 for x in prev))


def iso(t):
    return datetime.fromtimestamp(t/1000,timezone.utc).isoformat()


def episodes(labels):
    out={}
    for t,state in sorted(labels.items()):
        guard(t)
        out[t]=out[t-DAY] if labels.get(t-DAY)==state else t
    return out


def resolve(times,root):
    import features135,oi135
    bars=features135.inputs(times,root)
    oi=oi135.observations(times,root)
    args,liquidations={},{}
    for t in times:
        a,b,c,d,r,prev,now=bars[t]
        x,y,n=oi[t]
        args[t]=(a,b,c,d,r,x,y,prev,now)
        liquidations[t]=n
    return args,liquidations


def score(period,bp,model,ledger,base,missing,eps):
    trades,audit=ledger
    excluded=top5(weekly(base))
    ref=summarize(base,excluded)
    s=summarize(trades,excluded)
    grouped=defaultdict(list)
    for row in audit:
        grouped[eps[row['entry']//DAY*DAY]].append(row['pnl'])
    sums={k:math.fsum(v) for k,v in grouped.items()}
    strongest=max(sums,key=sums.get) if sums else None
    rest=s['total']-sums[strongest] if len(sums)>1 else None
    ok=(not missing and s['own'] is not None and ref['own'] is not None and
        s['own']>max(0,ref['own']) and s['common']>0 and s['dd_pct']<=ref['dd_pct']
        and (s['total']>=.9*ref['total'] if ref['total']>0 else s['total']>0))
    return dict(period=period,bp=bp,model=model,missing=missing,
                longs=sum(r['side']=='long' for r in audit),shorts=sum(r['side']=='short' for r in audit),
                weeks=s['weeks'],net=s['total'],dd=s['dd_pct'],ex5=s['own'],ex_base5=s['common'],
                episodes=len(sums),best_start=iso(strongest)[:10] if strongest else None,
                ex_best_episode=rest,passes=ok)


def accounts(longs,shorts,labels,features):
    out=[]
    trades=[]
    eps=episodes(labels)
    with Path(__file__).with_name('switch130.csv').open() as f:
        refs={(r['period'],int(r['bp']),r['mode']):r for r in csv.DictReader(f)}
    for period,start,stop in switch130.PERIODS:
        left,right=([r for r in rows if start<=r[0]<stop] for rows in (longs,shorts))
        recovered=[r for r in left if r[5]]
        for bp in (7,14):
            def sim(rows,other,mode):
                return switch130.simulate(rows,other,labels,bp,mode)
            long=sim(recovered,[],'adaptive')
            pair=sim(recovered,right,'equal')
            old=sim(left,right,'equal')
            for label,book in [('recovery',long),('equal_recovery',pair),('equal',old)]:
                ref=refs[period,bp,label]
                if len(book[0])!=int(ref['n']) or abs(sum(x[1] for x in book[0])-float(ref['net']))>1e-6:
                    raise ValueError('M19.130 mismatch')
            if period=='2024-26' and bp==14:
                trades=long[1]
            for label,book,comp in [('long',long,long),('mix',pair,pair),('M19.125',old,pair),
                                    ('cash',sim(recovered,[],'equal'),pair)]:
                out.append(score(period,bp,label,book,comp[0],0,eps))
            for i,key in enumerate(GATES):
                known=[(r,features[r[0]-5*M][i]) for r in recovered]
                missing=sum(flag is None for r,flag in known)
                keep=[r for r,flag in known if flag is True]
                for label,other,mode,comp in [('long',[],'adaptive',long),('mix',right,'equal',pair)]:
                    book=sim(keep,other,mode)
                    out.append(score(period,bp,label+'_'+key,book,comp[0],missing,eps))
    return out,trades


def diagnostics(trades,labels,args,liq,after):
    eps=episodes(labels)
    out=[]
    for trade in trades:
        t=trade['entry']-5*M
        a,b,c,d,r,x,y,prev,now=args[t]
        f=flags(*args[t])
        out.append(dict(signal=iso(t),phase=trade['phase'],episode=iso(eps[t//DAY*DAY])[:10],
                        net=trade['pnl'],sell0=a-b,sell1=c-d,buy_share0=b/a,buy_share1=d/c,
                        return1h=r,oi_change=None if None in (x,y) else y/x-1,
                        short_liqs=liq[t],positive_before=sum(z>0 for z in prev),
                        positive_now=sum(z>0 for z in now),**dict(zip(GATES,f)),
                        higher_1h=after[t][0],higher_4h=after[t][1],higher_24h=after[t][2]))
    return out


def run(root):
    import features135
    left,right,labels=switch130.inputs(root)
    times=[x[0]-5*M for x in left]
    args,liq=resolve(times,root)
    features={t:flags(*x) for t,x in args.items()}
    scores,trades=accounts(left,right,labels,features)
    # Forward labels only after simulation, and never passed to accounts.
    after=features135.forward(times,root)
    detail=diagnostics(trades,labels,args,liq,after)
    print('coverage',len(times),sum(v[1] is not None for v in features.values()),
          sum(x is not None for x in liq.values()))
    return scores,detail


if __name__=='__main__':
    scores,detail=run(Path(sys.argv[1]))
    write('scores135.csv',scores)
    write('trades135.csv',detail)
