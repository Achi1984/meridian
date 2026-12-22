"""Fixed pair contest #2230. No orders. Timestamps are UTC milliseconds."""
from math import log,fsum,isclose
from statistics import stdev
from candidate import codex

BAR=900000
COST=.0008
SIZE=125.


def claude(a,b):
    # Claude submission V12-175-CLAUDE-2230, before any results.
    x=[log(u['close']/v['close']) for u,v in zip(a,b)]
    changes=[v-u for u,v in zip(x,x[1:])]
    sigma=stdev(changes)
    r=x[-1]-x[-17]
    if sigma>0 and abs(r)>=max(.004,8*sigma) and r*changes[-1]<0:
        return -1 if r>0 else 1
    return 0


def margin(a,b,ar,br,t,side):
    # Ex ante scenario: one quarter of last absolute ratio move vs two
    # round trips plus unfavorable funding observed over the preceding 4h.
    move=abs(log(a[-1]['close']/b[-1]['close'])-log(a[-17]['close']/b[-17]['close']))
    drag=fsum(max(0,side*ar.get(u,0))+max(0,-side*br.get(u,0))
              for u in range(t-16*BAR,t,BAR))
    return move*.25-4*COST-drag


def leg(bars,rates,i,side,size):
    first=bars[i]['open']
    q=size/first
    funding=0.
    marks=[]
    for j in range(i,i+17):
        bar=bars[j]
        if j>i:
            funding-=side*q*bar['open']*rates.get(bar['time'],0.)
        px=bar['open'] if j==i+16 else bar['close']
        gross=side*q*(px-first)
        cost=COST*q*(first+px)
        marks.append(gross+funding-cost)
    return dict(side=side,entry=first,exit=px,qty=q,funding=funding,cost=cost,gross=gross,net=marks[-1]),marks


def evaluate(panel,start,end,mode,gate=False):
    trades=[]
    times=list(range(start,end,BAR))
    curve=[0.]*len(times)
    attempts=blocked=0
    for coin in ('ETH','SOL'):
        a,ar=panel[coin]
        b,br=panel['BTC']
        offset=(start-a[0]['time'])//BAR
        if offset<96 or any([v['time'] for v in rows[offset-96:offset+len(times)]]!=list(range(start-96*BAR,end,BAR)) for rows in (a,b)):
            raise ValueError('incomplete pair panel')
        busy=-1
        capital=500.
        for j,t in enumerate(times):
            if j<=busy or j+16>=len(times) or capital<=0:
                continue
            i=offset+j
            left,right=a[i-96:i],b[i-96:i]
            if mode=='momentum':
                diff=lambda k:left[k]['close']/left[k-16]['close']-right[k]['close']/right[k-16]['close']
                d=diff(-1)
                side=1 if d>=.015>diff(-2) else -1 if d<=-.015<diff(-2) else 0
                if side*(left[-1]['close']-left[-17]['close'])<=0:
                    side=0
            elif mode=='codex':
                side=codex(left,right)
            elif mode=='claude':
                side=claude(left,right)
            else:
                raise ValueError('unknown rule')
            if not side:
                continue
            attempts+=1
            buffer=margin(left,right,ar,br,t,side)
            if gate and buffer<=0:
                blocked+=1
                continue
            size=min(SIZE,capital/2)
            alt,x=leg(a,ar,i,side,size)
            btc,y=leg(b,br,i,-side,size)
            sums={k:alt[k]+btc[k] for k in ('gross','net','cost','funding')}
            trades.append(dict(coin=coin,at=t,end=t+16*BAR,alt=alt,btc=btc,buffer=buffer,**sums))
            busy=j+16
            capital+=sums['net']
            prev=0.
            for k,(u,v) in enumerate(zip(x,y)):
                curve[j+k]+=u+v-prev
                prev=u+v
    total=dd=0.
    peak=1000.
    for delta in curve:
        total+=delta
        peak=max(peak,1000+total)
        dd=max(dd,100*(1-(1000+total)/peak))
    result=summary(trades)
    if not isclose(result['net'],total,abs_tol=1e-8):
        raise ValueError('equity mismatch')
    return dict(**result,dd=dd,attempts=attempts,blocked=blocked,
                markets={c:summary([r for r in trades if r['coin']==c]) for c in ('ETH','SOL')}),trades


def summary(trades):
    totals={k:fsum(r[k] for r in trades) for k in ('gross','cost','funding','net')}
    winners=sorted((r['net'] for r in trades if r['net']>0),reverse=True)[:3]
    return dict(**totals,count=len(trades),stress=totals['net']-totals['cost'],
                without3=totals['net']-fsum(winners))
