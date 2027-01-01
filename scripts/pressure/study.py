"""Research only. All dates in UTC. One shared account per model and block."""
import csv,gzip,json
from collections import defaultdict
from statistics import mean
import numpy as np

BTC,ETH='BTCUSDT','ETHUSDT'
MODES=['reference','eth_strong','long','short','switch','pair_eth','pair_btc']


def write(name,rows):
    with open(name+'.csv','w') as f:
        out=csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n')
        out.writeheader()
        for row in rows:
            out.writerow({k:round(float(v),8) if isinstance(v,(float,np.floating)) else v for k,v in row.items()})


def sign(x):
    return int(x>0)-int(x<0)


def score(context,strength,alt,eth,events):
    a,b=context['oi_before'],context['oi_after']
    prior=[v for t,_,v in events if -32<=t<-24]
    if not (a and b and prior and context['dominance_delta'] and context['stable_delta'] and all(alt+eth)):
        return None
    oi=float(b)>float(a)
    pressure=[sign(v[1]/v[0]-w[1]/w[0]) for v,w in zip(alt,eth)]
    return [strength,-sign(float(context['dominance_delta'])),sign(float(context['stable_delta'])),
            *pressure,(1 if prior[-1]<=0 else -1) if oi else 0]


def window(w,h):
    flows,q,marks,events=w
    a,b=q[0],q[1 if h==12 else 2]
    if len(marks)<=h or not a or not b or not all(marks[:h+1]):
        raise ValueError('price')
    path=np.array(marks[:h+1])/a
    fees=np.zeros(h+1)
    past=[e for e in events if e[0]<=0]
    if not past or past[-1][0]<=-8:
        raise ValueError('funding start')
    prev,interval,_=past[-1]
    for t,i,v in events:
        if 0<t<=h:
            if t-prev!=i and not (i!=interval and 0<t-prev<i and t%i==0):
                raise ValueError('funding gap')
            fees[t]=path[t]*v
            prev,interval=t,i
    if h-prev>=interval:
        raise ValueError('funding end')
    return path,fees.cumsum(),b/a


def load():
    with open('signals.csv') as f:
        groups=defaultdict(dict)
        for r in csv.DictReader(f):
            groups[r['day']][r['coin']]=r
    with open('context.csv') as f:
        contexts={(r['day'],r['coin']):r for r in csv.DictReader(f)}
    data={}
    for i in range(4):
        with gzip.open(f'pressure{i}.gz','rt') as f:
            for d,c,*w in map(json.loads,f):
                assert (d,c) not in data
                data[d,c]=w
    assert len(data)==1285 and len(groups)==257 and len(contexts)==771
    days,features,audit=[],[],[]
    for d,group in groups.items():
        assert d<'2026-11-30'
        block=group[BTC]['block']
        coins=[BTC,ETH]+[c for c in group if c not in (BTC,ETH)]
        strength=sign(float(group[ETH]['weekend'])-float(group[BTC]['weekend']))
        active=[]
        for c in coins[2:]:
            r=group[c]
            ctx=contexts[d,c]
            flows,_,_,rates=data[d,c]
            votes=score(ctx,strength,flows,data[d,ETH][0],rates)
            total=sum(votes) if votes else None
            direction=0 if total is None else int(total>=3)-int(total<=-3)
            active.append((float(r['distance']),int(r['selected']),direction))
            info=dict(day=d,block=block,coin=c,total=total,direction=direction)
            for name,bars in [('spot',flows[0]),('futures',flows[1]),('ethspot',data[d,ETH][0][0]),('ethfutures',data[d,ETH][0][1])]:
                info[name+'_volume']=bars[0] if bars else None
                info[name+'_buy_share']=bars[1]/bars[0] if bars else None
            info.update(zip(('strength','dominance','stable','spot','futures','crowding'),votes or [None]*6))
            features.append(info)
        for h in (12,96):
            legs,errors=[],[]
            for c in coins:
                try:
                    legs.append(window(data[d,c],h))
                except ValueError as exc:
                    errors.append(c+' '+str(exc))
            audit.append(dict(day=d,block=block,h=h,reason=' | '.join(errors)))
            if not errors:
                days.append((d,block,h,strength,active,tuple(np.array(x) for x in zip(*legs))))
    write('features',features)
    write('coverage',audit)
    return days


def sizes(cash,active,strength,mode):
    pos=np.zeros(5)
    for j,(dist,old,direction) in enumerate(active,2):
        if mode in ('reference','eth_strong'):
            direction=-old if mode=='reference' or strength>0 else 0
        if mode=='long' and direction<0 or mode=='short' and direction>0:
            continue
        pos[j]=direction*min(1000,.9*cash,.01*cash/dist)/6
        if mode in ('reference','eth_strong','pair_eth','pair_btc'):
            pos[int(mode!='pair_btc')]-=pos[j]
    return pos


def account(days,mode,fee,skip=()):
    cash=peak=1000.
    dd=0.
    log=[]
    for d,_,_,strength,active,(path,paid,exit_price) in days:
        if d in skip:
            continue
        pos=sizes(cash,active,strength,mode)
        gross=abs(pos).sum()
        if not gross:
            continue
        exposure=abs(pos)@path
        equity=cash+pos@(path-1-paid)-fee*(gross+exposure)
        liq=np.flatnonzero(equity<=.05*exposure)
        if len(liq):
            m=liq[0]
            end=equity[m]-.01*exposure[m]
            equity=equity[:m+1]
        else:
            end=cash+pos@(exit_price-1-paid[:,-1])-fee*(gross+abs(pos)@exit_price)
        values=np.r_[peak,cash-2*fee*gross,equity,end]
        peaks=np.maximum.accumulate(values)
        peak=peaks[-1]
        dd=max(dd,max(1-values/peaks))
        log.append(dict(day=d,nominal=gross,btc=pos[0],eth=pos[1],longs=sum(pos[2:]>0),
                        shorts=sum(pos[2:]<0),net=end-cash,balance=end,liquidated=bool(len(liq))))
        cash=end
        if len(liq) or cash<=0:
            break
    return dict(n=len(log),net=cash-1000,dd=100*dd,liq=any(t['liquidated'] for t in log)),log


def run():
    days=load()
    summary,ledger=[],[]
    for h in (12,96):
        for block in ('early','late'):
            sub=[x for x in days if x[1]==block and x[2]==h]
            for mode in MODES:
                info=dict(block=block,h=h,mode=mode)
                row=dict(**info,available=len(sub))
                for mult in (1,2):
                    args=(sub,mode,.001*mult)
                    full,log=account(*args)
                    omit=[t['day'] for t in sorted(log,key=lambda x:-x['net'])[:5]]
                    stress,trim=account(*args,omit)
                    for n,lines in ((0,log),(5,trim)):
                        ledger.extend(dict(**info,cost=mult,trim=n,**t) for t in lines)
                    if mult==1:
                        row.update(**full,ex5=stress['net'])
                    else:
                        row.update(double=full['net'],double_dd=full['dd'],combined=stress['net'])
                    row['any_liq']=bool(row.get('any_liq') or full['liq'] or stress['liq'])
                if mode=='reference':
                    ref=row
                row['passed']=row['n']>=30 and min(row['net'],row['combined'])>0 and not row['any_liq'] and row['dd']<=ref['dd'] and row['net']>ref['net']
                summary.append(row)
    write('results',summary)
    write('ledger',ledger)


if __name__=='__main__':
    run()
