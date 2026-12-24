"""Offline only. No mark prices => proxy experiments only, never promotable."""
import csv, sys, json, gzip, hashlib
from datetime import datetime, date, timezone
from types import SimpleNamespace
import numpy as np
import pandas as pd
from calendar60 import ROOT,universe,entry
from independent.reference import exit_short
import binance
sys.path.extend(str(ROOT/p) for p in ['half','registry'])
from shared import simulate
from register import weekly,holm,test_matrix

def read(path):
    with open(path) as f:
        return list(csv.DictReader(f))

def paths():
    for i in range(8):
        with gzip.open(f'ok{i}.gz') as f:
            yield from map(json.loads,f)

def stop(a):
    limit=1.1*a[0,0]
    hits=np.flatnonzero(a[:-1,1]>=limit*(1-1e-13))
    if not len(hits): return 7200,a[-1,0],'time'
    j=int(hits[0])
    return j+1,max(limit,a[j,0],a[j+1,0]),'stop'

def funding(a,r):
    times=sorted(map(int,r['rates']))
    if not times or times[0]!=0 or times[-1]!=7200 or not set(np.diff(times))<={60,120,240,360,480}:
        return None
    flows=np.zeros(7201)
    for i in times:
        offset=r['offset'][str(i)]
        if not 0<=offset<60000: raise ValueError('invalid offset')
        booked=i+int(offset>0)
        if not 0<booked<=7200: continue
        rate=r['rates'][str(i)]
        if not np.isfinite(rate) or abs(rate)>1 or a[i-1,3]<=0: return None
        flows[booked]=rate*a[i-1,2]/a[0,0]
    return np.cumsum(flows)

def half(flow,t,offsets=None):
    hit=np.flatnonzero(flow<=-.005)
    if not len(hit): return None
    j=int(hit[0])
    # Delayed prints become visible at the next open, exact ones wait one minute.
    when=j if (offsets or {}).get(str(j-1),0)>0 else j+1
    return when if when<t else None

def records():
    official={r['coin']:r['launch_utc'] for r in read('official.csv')}
    flags={r['coin']:r['flag'] for r in read('flags.csv')}
    with open('prints.csv') as f:
        tape={(c,d) for c,d,status,n,*_ in csv.reader(f) if status=='observed' and int(n)>0}
    todo={c['inst']:c for c in universe() if c['status'] in ('flat','directional')}
    events=[]; signals=[]; sources=[]
    for r in paths():
        inst=r['inst']
        c=todo.pop(inst)
        d=r['day']
        if d!=str(c['day']): raise ValueError(inst)
        coin=inst.replace('-USDT-SWAP','USDT')
        first=datetime.fromtimestamp(r['first']/1000,timezone.utc).isoformat() if r['first'] else ''
        launch=official.get(coin,'')
        for u,h in r['sources'].items():
            sources.append((u.split('/')[-1].split('?')[0],h))
        e=dict(inst=inst,day=d,btc=c['btc'],first_in_archive=first,announced=launch,
               eligible=0,reason='',minutes=len(r['bars']),rates=len(r['rates']),
               max_offset_ms=max(r.get('offset',{}).values(),default=None))
        events.append(e)
        if c['status']!='flat': e['reason']='directional'
        elif coin in flags: e['reason']=flags[coin]
        elif not launch or entry(launch)!=d: e['reason']='unverified'
        elif not first or entry(first)!=d: e['reason']='first_day'
        elif (coin,d) not in tape: e['reason']='no_tape'
        elif len(r['bars'])!=7201 or any('candlesticks' in u for u,_ in r['errors']): e['reason']='path'
        if e['reason']: continue
        a=np.array([r['bars'][str(i)] for i in range(7201)])
        if not np.isfinite(a).all() or a[:,:3].min()<=0 or (a[:,1]<a[:,0]).any(): raise ValueError(inst)
        t,y,why=stop(a)
        if (t,y,why)!=exit_short(a[:-1,:2],a[-1,0]): raise ValueError('independent exit')
        if min(a[0,3],a[t,3],a[-1,3])<=0:
            e['reason']='no_fill_print'
            continue
        x=a[0,0]
        e.update(eligible=1,hold_before_funding=100*(1-a[-1,0]/x)-.1*(1+a[-1,0]/x),
                 stop_before_funding=100*(1-y/x)-.1*(1+y/x),exit_min=t,exit_reason=why)
        flow=funding(a,r)
        if flow is None or r['errors']:
            e['reason']='price_only'
            continue
        part=half(flow,t,r['offset'])
        if part and a[part,3]<=0:
            e['reason']='no_partial_print'
            continue
        e.update(reason='proxy',funding_proxy=100*flow[t],partial=part)
        signals.append(SimpleNamespace(coin=coin,day=date.fromisoformat(d),age=7,side=-1,vol=.10,
            price=a[:,0]/x,funding=flow,stop=(t,y/x,why),part=part,alarm=None))
    if todo: raise ValueError('missing instruments')
    with open('archives.sha256','w') as f:
        for name,h in sorted(sources): print(h+'  '+name,file=f)
    return pd.DataFrame(events).sort_values('inst'),signals

def run():
    ev,signals=records()
    ev.to_csv('events.csv',index=False)
    pd.DataFrame(binance.paired()).to_csv('pairs.csv',index=False)
    print(ev.reason.value_counts(),binance.compare())
    print(ev.query('eligible==1').groupby(ev.btc>=0)[['hold_before_funding','stop_before_funding']].agg(['size','mean']))
    results=[]; fills=[]; vectors=[]
    for mode in ('base','half'):
        batch=[SimpleNamespace(**{**vars(s),'part':s.part if mode=='half' else None}) for s in signals]
        for bp in (10,20):
            stats,ledger=simulate(batch,{},bp)
            f=pd.DataFrame(ledger)
            fills.extend(dict(mode=mode,bp=bp,**r) for r in ledger)
            results.append(dict(mode=mode,bp=bp,**stats,early=f.net[f.day<date(2023,12,27)].sum(),
                late=f.net[f.day>=date(2024,1,1)].sum(),partials=f.partial.count(),funding=f.funding.sum(),
                verified_marks=False,approved=False))
            if bp==10: vectors.append(weekly(f.day,f.net))
    t,p=test_matrix(np.column_stack(vectors))
    history=pd.read_csv(ROOT/'guard50/family.csv')[['id','p']]
    if len(history)!=98: raise ValueError('family')
    fam=pd.concat([history,pd.DataFrame(dict(id=['OKX-D7-base','OKX-D7-half'],p=p))],ignore_index=True)
    fam['holm100']=holm(fam.p.to_numpy())
    for i in range(2):
        a,b=results[2*i:2*i+2]
        adj=fam.holm100.iloc[98+i]
        a.update(t=t[i],p=p[i],holm100=adj,bonf=min(1.,100*p[i]),
            statistical_pass=bool(t[i]>3 and adj<=.05 and 100*p[i]<=.05 and b['ex5']>0 and
              all(r['n']>=100 and min(r['early'],r['late'])>0 and r['dd_pct']<15 and
                  not r['liquidations'] and not r['halted'] for r in (a,b))))
    for name,df in [('family',fam),('results',pd.DataFrame(results)),('fills',pd.DataFrame(fills))]:
        df.to_csv(name+'.csv',index=False,float_format='%.11f')
    print(pd.DataFrame(results)[['mode','bp','n','net','dd_pct','ex5','partials','t','p']])

if __name__=='__main__': run()
