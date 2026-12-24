"""Frozen offline test #2381, no runtime hooks."""
from datetime import date
from types import SimpleNamespace
import sys
import numpy as np
import pandas as pd
from source65 import paths,HERE
ROOT=HERE.parent
sys.path.insert(0,str(ROOT/'guard50'))
import run50
from shared import simulate
from study import trigger
from skeptic.reference import first_trigger
from register import weekly,holm,test_matrix
from independent65.reference import funding

def limit_week(signals):
    chosen={}
    for s in sorted(signals,key=lambda s:(s.day,s.coin)):
        chosen.setdefault(s.day.isocalendar()[:2],s)
    return list(chosen.values())

def carry(r):
    bars=r['bars']
    x=bars['0'][0]
    inc=np.zeros(7201)
    payments=[]
    part=None
    cumulative=0.
    for i in sorted(map(int,r['rates'])):
        offset=r['offset'][str(i)]
        if not 0<=offset<60000: raise ValueError('offset')
        ms=i*60000+offset
        if not 0<ms<=7200*60000: continue
        rate=r['rates'][str(i)]
        # Never use the final bar as predecessor for a payment in minute 0.
        mark=bars[str(i-1)][2]
        if not np.isfinite(rate) or not 0<mark<np.inf or bars[str(i-1)][3]<=0:
            raise ValueError('missing proxy')
        payments.append((ms,rate,mark))
        flow=rate*mark/x
        inc[i+int(offset>0)]+=flow
        cumulative+=flow
        if part is None and cumulative<=-.005: part=i+1
    return inc.cumsum(),part,payments

def alarm(a):
    # #2366 uses quote turnover. A missing series disables only the alarm.
    if np.isnan(a[:,4]).all(): return None
    if not np.isfinite(a[:,4]).all() or a[:,4].min()<0:
        raise ValueError('incomplete turnover')
    bars=a[:,[0,1,1,2,4]]
    result=trigger(bars)
    if result!=first_trigger(bars.tolist()): raise ValueError('alarm mismatch')
    return result

def signals_ok():
    out=[]; pay={}
    for r in paths():
        a=np.array([r['bars'][str(i)] for i in range(7201)],float)
        if not np.isfinite(a[:,:4]).all() or a[:,:3].min()<=0: raise ValueError('bad prices')
        x=a[0,0]
        hits=np.flatnonzero(a[:-1,1]>=x*1.1*(1-1e-13))
        t=int(hits[0])+1 if len(hits) else 7200
        y=max(1.1*x,a[t-1,0],a[t,0]) if len(hits) else a[t,0]
        flow,part,payments=carry(r)
        # Reuse the frozen 60-minute move and 15-minute volume ratio.
        sq=alarm(a[:-1])
        coin=r['inst'].replace('-USDT-SWAP','USDT')
        pay[coin]=(x,payments)
        out.append(SimpleNamespace(coin=coin,day=date.fromisoformat(r['day']),age=7,
            side=-1,vol=.1,price=a[:,0]/x,funding=flow,alarm=None,part=None,
            stop=(t,y/x,'stop' if len(hits) else 'time'),sq=sq,fp=part))
    if len(pay)!=61: raise ValueError('cohort')
    return out,pay

def choose(s,mode):
    pair={'base':[], 'funding':[s.fp], 'squeeze':[s.sq], 'combined':[s.fp,s.sq]}[mode]
    part=min((j for j in pair if j and j<s.stop[0]),default=None)
    return SimpleNamespace(**{**vars(s),'part':part})

def check_cash(f,pay):
    for row in f.itertuples():
        x,events=pay[row.coin]
        end=row.minutes*60000
        part=None if pd.isna(row.partial) else int(row.partial)*60000
        value=funding(row.amount,x,end,part,[p for p in events if p[0]<=end])
        if abs(row.funding-value)>1e-9: raise ValueError('Claude reference mismatch')

def run():
    ok,pay=signals_ok()
    data=run50.inputs()
    out=[]; vectors=[]; names=[]
    for venue in ['OKX','Binance']:
        for mode in ['base','funding','weekly','squeeze','combined']:
            rule='funding' if mode=='weekly' else mode
            new=mode=='weekly' or (venue=='OKX' and mode in ('squeeze','combined'))
            batch=([choose(s,rule) for s in ok] if venue=='OKX' else
                   run50.setup(data,'half' if rule=='squeeze' else rule,'normal'))
            if mode=='weekly': batch=limit_week(batch)
            for bp in (10,20):
                if venue=='Binance' and mode=='combined':
                    stats,ledger=run50.simulate(batch,bp,run50.checked_cap)
                else:
                    stats,ledger=simulate(batch,{},bp)
                f=pd.DataFrame(ledger)
                if venue=='OKX': check_cash(f,pay)
                elif mode!='weekly':
                    old=pd.read_csv(ROOT/'guard50/results.csv')
                    ref=old[(old['mode']==('half' if mode=='squeeze' else mode))&
                            (old.scenario==('normal' if bp==10 else 'double'))].iloc[0]
                    for k in ('n','net','dd_pct','ex5'):
                        np.testing.assert_allclose(stats[k],ref[k],atol=1e-7,rtol=0)
                w=weekly(f.day,f.net)
                pos=w[w>0]
                out.append(dict(venue=venue,mode=mode,bp=bp,**stats,active_weeks=len(set(d.isocalendar()[:2] for d in f.day)),
                    top5_pct=100*sum(sorted(pos)[-5:])/sum(pos) if len(pos) else None,
                    parts=f.partial.count(),early=f.net[f.day<date(2023,12,27)].sum(),
                    late=f.net[f.day>=date(2024,1,1)].sum(),approved=False))
                if new:
                    f[['day','coin','amount','minutes','partial','net','fees','funding']].to_csv(
                        HERE/f'{venue}_{mode}_{bp}.csv',index=False,float_format='%.10f')
                    if bp==10:
                        vectors.append(w)
                        names.append(venue+'-'+mode)
    t,p=test_matrix(np.column_stack(vectors))
    history=pd.read_csv(ROOT/'ok60/family.csv')[['id','p']]
    if len(history)!=100: raise ValueError('family')
    fam=pd.concat([history,pd.DataFrame(dict(id=names,p=p))],ignore_index=True)
    fam['holm104']=holm(fam.p.to_numpy())
    for i,name in enumerate(names):
        a,b=[r for r in out if r['venue']+'-'+r['mode']==name]
        adj=fam.holm104.iloc[100+i]
        a.update(t=t[i],p=p[i],holm104=adj,bonf=min(1.,104*p[i]),
            statistical_pass=bool(t[i]>3 and adj<=.05 and 104*p[i]<=.05 and b['ex5']>0 and
              all(r['n']>=100 and min(r['early'],r['late'])>0 and r['dd_pct']<15 and
                  not r['liquidations'] and not r['halted'] for r in (a,b))))
    for name,df in [('family',fam),('results',pd.DataFrame(out))]:
        df.to_csv(HERE/(name+'.csv'),index=False,float_format='%.11f')
    print(df[['venue','mode','bp','n','net','dd_pct','ex5','top5_pct','parts','t','holm104']].round(3).to_string(index=False))

if __name__=='__main__': run()
