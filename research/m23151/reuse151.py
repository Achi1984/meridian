"""Frozen #3025. Re-use only proceeds from a completed partial sale."""
from collections import defaultdict
from pathlib import Path
from types import SimpleNamespace as Position
import sys
import numpy as np
import pandas as pd
import account91 as prev
from replay import equity,split,algo_paths,phases,risk,Q,DAY


def amount(cash,bp):
    return min(50.,max(0.,min(cash))/(1+bp/10000))


def extra(track,i,j,t,size,bp,symbol,ref):
    n,p,v=track
    if not (0<=i<j<len(n) and 0<size<=50 and bp in (7,14) and v[i]>0 and v[j]>0):
        raise ValueError('bad fill')
    # Rebase net liquidation marks to the new units and charge the entry round trip.
    path=size*((n[i:j+1]-n[i])*p[0]/(100*p[i])-2*bp/10000)
    if ref and abs(ref(n.tolist(),p.tolist(),i,j,size,bp)-path[-1])>1e-8:
        raise ValueError('independent trade')
    return Position(entry=t,exit=t+(j-i)*Q,symbol=symbol,path=path,
                    volume=v[i:j+1],net=float(path[-1]),size=size)


def candidates(g,tracks,bp,market,labels,ref):
    taken,reasons=prev.choose([(r.entry,r.entry+r.win72_step*Q,r.symbol,r.win72)
                               for r in g.itertuples()],1)
    records=[]
    extras={'new':{},'old':{}}
    for r,reason in zip(g.itertuples(),reasons,strict=True):
        if not reason:
            owner=r
            cash=[50+tracks[r.Index,0,97]/2]*2
            continue
        if reason=='symbol' or owner.win72_step!=288:
            continue
        k=(r.entry-owner.entry)//Q
        if k not in (96,192) or owner.symbol==r.symbol or reason!='full':
            raise ValueError('invalid reuse')
        size=amount(cash,bp)
        if not size:
            continue
        t=r.entry+Q
        row=dict(market=market,bp=bp,entry=r.entry,owner=owner.entry,age=k//4,
                 symbol=r.symbol,held=owner.symbol,phase=labels[r.entry],
                 year=pd.Timestamp(r.entry,unit='ms').year,size=size)
        for h,(arm,x,offset) in enumerate([('new',r,0),('old',owner,k)]):
            pos=extra(tracks[x.Index],offset+1,offset+96,t,size,bp,x.symbol,ref)
            if pos.exit>owner.entry+3*DAY or size*(1+bp/10000)>cash[h]+1e-8:
                raise ValueError('budget')
            cash[h]+=pos.net
            extras[arm][r.entry]=(owner.entry,pos)
            row[arm]=pos.net
        records.append(row)
    return extras,records


def usage(rows):
    changes=defaultdict(float)
    for a,b,w in rows:
        changes[a]+=w
        changes[b]-=w
    times=sorted(changes)
    held=np.cumsum([changes[t] for t in times])
    if min(held)<-1e-7 or abs(held[-1])>1e-7:
        raise ValueError('accounting')
    return np.dot(held[:-1],np.diff(times)/3600000),max(held)


def run(root,out,ref=None,independent=None):
    df=pd.read_csv(out/'events.csv')
    tracks=np.load(out/'tracks.npy')
    algos=pd.read_csv(out/'algo_rows.csv')
    labels=phases(root,df)
    results,detail,groups=[],[],[]
    for (market,bp),g in df.groupby(['market','bp'],sort=False):
        bp=int(bp)  # pandas group keys may be numpy scalars
        era='early' if market=='early' else 'OKX'
        a,z=risk.WINDOWS[era]
        ag=algos[(algos.era==era)&(algos.bp==bp)]
        ap=algo_paths(root,ag,bp)
        extras,records=candidates(g,tracks,bp,market,labels,ref)
        detail.extend(records)
        grid=pd.period_range(pd.Timestamp(a,unit='ms'),pd.Timestamp(z-1,unit='ms'),freq='W-SUN')
        def weeks(pairs):
            t,v=zip(*pairs)
            return pd.Series(v,index=pd.to_datetime(t,unit='ms').to_period('W-SUN')).groupby(level=0).sum().reindex(grid,fill_value=0.)
        for slots in [1,2,3]:
            for model in ['base','win72','half','old','new']:
                key=dict(market=market,bp=bp,slots=slots,model=model)
                orders=[]
                for x in g.itertuples():
                    n,_,v=tracks[x.Index]
                    end=96 if model=='base' else x.win72_step
                    path=(n if model in ('base','win72') else split(n))[:end+1]
                    orders.append(Position(entry=x.entry,exit=x.entry+end*Q,symbol=x.symbol,
                                           net=path[-1],path=path,volume=v))
                if slots>1:
                    orders.extend(Position(entry=x.entry,exit=x.exit,symbol='ALGO',net=x.base)
                                  for x in ag.itertuples())
                orders.sort(key=lambda x:(x.entry,x.symbol=='ALGO',x.symbol))
                def select(rows,limit):
                    idx,reasons=prev.choose([(x.entry,x.exit,x.symbol,x.net) for x in rows],limit)
                    if 'cash' in reasons or (slots==3 and 'full' in reasons):
                        raise ValueError('unmodelled budget conflict')
                    return [rows[i] for i in idx]
                if slots==2:
                    deals=select([x for x in orders if x.symbol!='ALGO'],1)+select([x for x in orders if x.symbol=='ALGO'],1)
                else:
                    deals=select(orders,slots)
                addon=extras.get(model,{}) if slots<3 else {}
                legs,payouts,positions=[],[],[]
                cycles=defaultdict(float)
                anchors={}
                for x in deals:
                    t=x.entry
                    positions.append(x)
                    anchors[t]=x.exit if x.symbol=='ALGO' else t+DAY
                    cycles[t]+=x.net
                    if x.symbol!='ALGO' and model in ('half','old','new') and x.exit==t+3*DAY:
                        cut=t+97*Q
                        legs.extend([(t,cut,50.),(t,x.exit,50.)])
                        payouts.extend([(cut,x.path[97]/2),(x.exit,x.net-x.path[97]/2)])
                    else:
                        legs.append((t,x.exit,100.))
                        payouts.append((x.exit,x.net))
                for parent,x in addon.values():
                    if parent not in cycles:
                        raise ValueError('missing owner')
                    positions.append(x)
                    legs.append((x.entry,x.exit,float(x.size)))
                    payouts.append((x.exit,x.net))
                    cycles[parent]+=x.net
                if any(not a<=start<stop<z for start,stop,_ in legs):
                    raise ValueError('calendar')
                hours,peak=usage(legs)
                if independent:
                    np.testing.assert_allclose([hours,peak],list(map(float,independent(legs))),rtol=1e-9,atol=1e-6)
                if peak>100*slots+1e-6:
                    raise ValueError('leverage')
                curve,holes=equity(positions,ap)
                net=sum(cycles.values())
                if min(curve)<peak+1 or abs(curve[-1]-1000-net)>1e-6:
                    raise ValueError('capital')
                weekly=weeks([(anchors[t],v) for t,v in cycles.items()])
                if model=='base':
                    baseline=weekly
                if model=='old':
                    old=weekly
                lo,hi=prev.band(weekly-baseline)
                paired=prev.band(weekly-old) if model=='new' else (None,None)
                ex5=prev.stress(cycles.values())
                exw=prev.stress(weeks(payouts))
                results.append(dict(**key,n=len(deals),extra=len(addon),net=net,delta=net-baseline.sum(),
                    dd15=prev.drawdown(curve),holes=holes,peak=peak,hours=hours,
                    utilization_pct=hours/((z-a)/3600000*slots),per1000=1000*net/hours,
                    ex5=ex5,ex5weeks=exw,low=lo,high=hi,paired_low=paired[0],paired_high=paired[1],
                    passed=lo>0 and min(net,ex5,exw)>0))
                for x in deals:
                    groups.append(dict(**key,year=pd.Timestamp(x.entry,unit='ms').year,
                        phase='ALGO' if x.symbol=='ALGO' else labels[x.entry],net=cycles[x.entry]))
    summary=pd.DataFrame(results)
    prior=pd.read_csv(Path(__file__).resolve().parents[1]/'m23101/accounts.csv')
    check=summary.merge(prior,on=['market','bp','slots','model'],validate='1:1')
    if len(check)!=48:
        raise ValueError('population')
    for col in ['net','dd15','ex5','ex5weeks','low','high']:
        np.testing.assert_allclose(check[col+'_x'],check[col+'_y'],atol=1e-6,rtol=0)
    d=pd.DataFrame(detail)
    d['edge']=d.new-d.old
    table=d.groupby(['market','bp','year','phase']).agg(n=('edge','size'),size=('size','sum'),
        new=('new','sum'),old=('old','sum'),edge=('edge','sum')).reset_index()
    group=pd.DataFrame(groups).groupby(['market','bp','slots','model','year','phase']).net.sum().reset_index()
    for name,data in [('accounts',summary),('pairs',table),('cycles',group),('detail',d)]:
        data.to_csv(out/(name+'.csv'),index=False,float_format='%.8f')
    print(len(check),'reference accounts,',len(d),'pairs,',len(summary),'accounts')
    return d


if __name__=='__main__':
    run(*map(Path,sys.argv[1:]))
