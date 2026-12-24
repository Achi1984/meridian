"""M13.66–70. Offline controls and eight preregistered tests #2384."""
from collections import Counter
from datetime import date
import json
from types import SimpleNamespace
import numpy as np
import pandas as pd
from inputs70 import ROOT,HERE
from independent70.reference import size
from study65 import signals_ok,choose,limit_week,run50,check_cash,weekly,holm,test_matrix
from stress70 import run as execution

NEW=('liquid','weekly','both','phase')
MODES=('funding','strict')+NEW

def amount(raw,vol,count,mode):
    if mode not in NEW[:3]: raise ValueError(mode)
    value=raw
    if mode!='weekly':
        if len(vol)!=60 or any(x is None or not np.isfinite(x) or x<0 for x in vol):
            value=0.
        else: value=min(value,.01*vol[-1],.01*float(np.median(vol)))
    if mode!='liquid': value=min(value,raw/(2**count))
    value=value if value>=5 else 0.
    if abs(value-size(float(raw),vol,count,mode))>1e-10: raise ValueError('size reference mismatch')
    return value

class Budget:
    """The historical simulator reserves and fills nonzero amounts synchronously.
    Verify a one-to-one match against actual fills before emitting any result."""
    def __init__(self,mode,vol):
        self.mode,self.vol=mode,vol
        self.count=Counter()
        self.accepted={}
        self.capped=0

    def __call__(self,raw,key):
        coin,day=key
        week=day.isocalendar()[:2]
        x=amount(raw,self.vol[key],self.count[week],self.mode) if self.mode in NEW[:3] else raw
        if x>0:
            if key in self.accepted: raise ValueError('duplicate reservation')
            self.accepted[key]=x
            self.count[week]+=1
            self.capped+=int(x<raw)
        return x

    def audit(self,ledger):
        if len(ledger)!=len(self.accepted) or any(
            self.accepted[(r['coin'],r['day'])]!=r['amount'] for r in ledger):
            raise ValueError('unfilled reservation')

def account(batch,vol,btc,mode,bp):
    selected=limit_week(batch) if mode=='strict' else batch
    copies=[]
    for s in selected:
        k=s.coin,s.day
        if not date(2021,12,1)<=s.day<=date(2026,11,25) or not abs(btc[k])<=5:
            raise ValueError(k)
        part=None if mode=='phase' and btc[k]>=0 else s.part
        copies.append(SimpleNamespace(**{**vars(s),'depth':k,'part':part,'cause':'funding'}))
    budget=Budget(mode,vol)
    stats,ledger=run50.simulate(copies,bp,budget)
    budget.audit(ledger)
    stats['blocked']=stats.pop('depth')
    stats['capped']=budget.capped
    f=pd.DataFrame(ledger).drop(columns=['depth','cause','reduced','restored'])
    f['negative']=[btc[r.coin,r.day]<0 for r in f.itertuples()]
    w=weekly(f.day,f.net)
    positive=w[w>0]
    stats.update(parts=f.partial.count(),early=f.net[f.day<date(2023,12,27)].sum(),
        late=f.net[f.day>=date(2024,1,1)].sum(),
        top5_pct=100*sum(sorted(positive)[-5:])/sum(positive) if len(positive) else None)
    return stats,f,w

def run():
    old=pd.read_csv(ROOT/'ok65/results.csv')
    ok,pay=signals_ok()
    bi=run50.setup(run50.inputs(),'funding','normal')
    events=pd.read_csv(ROOT/'events2329.csv').query("age==7 and phase=='flat'")
    moves={'Binance':{(r.coin,date.fromisoformat(r.day)):r.btc for r in events.itertuples()},
           'OKX':{(r.inst.replace('-USDT-SWAP','USDT'),date.fromisoformat(r.day)):r.btc
             for r in pd.read_csv(ROOT/'ok60/events.csv').itertuples() if r.reason=='proxy'}}
    activity={'OKX':{},'Binance':{}}
    for i in range(7):
        with (HERE/f'volume{i}.jsonl').open() as stream:
            for v,c,d,vol in map(json.loads,stream):
                key=c,date.fromisoformat(d)
                if key in activity[v]: raise ValueError('duplicate')
                activity[v][key]=vol
    summary=[]; ledgers=[]; vectors=[]; names=[]; matched=[]
    for venue,batch in [('OKX',[choose(s,'funding') for s in ok]),('Binance',bi)]:
        if set(activity[venue])!={(s.coin,s.day) for s in batch}: raise ValueError('volume keys')
        # Post-hoc coverage diagnostic. Remove missing observations only.
        complete=[s for s in batch if len(activity[venue][s.coin,s.day])==60 and
                  all(x is not None and np.isfinite(x) for x in activity[venue][s.coin,s.day])]
        for bp in (10,20):
            stats,control,_=account(complete,activity[venue],moves[venue],'funding',bp)
            if venue=='OKX': check_cash(control,pay)
            matched.append(dict(venue=venue,bp=bp,removed=len(batch)-len(complete),
                n=stats['n'],net=stats['net'],ex5=stats['ex5'],dd=stats['dd_pct']))
        for mode in MODES:
            for bp in (10,20):
                stats,f,w=account(batch,activity[venue],moves[venue],mode,bp)
                if venue=='OKX': check_cash(f,pay)
                if mode not in NEW:
                    ref=old[(old.venue==venue)&(old.bp==bp)&(old['mode']==('weekly' if mode=='strict' else mode))].iloc[0]
                    for k in ('n','net','dd_pct','ex5','parts','top5_pct'):
                        np.testing.assert_allclose(stats[k],ref[k],atol=1e-7,rtol=0)
                elif bp==10:
                    vectors.append(w)
                    names.append(venue+'-'+mode)
                info=dict(venue=venue,mode=mode,bp=bp)
                summary.append(dict(**info,**stats,approved=False))
                ledgers.append(f.assign(**info))
    fills=pd.concat(ledgers,ignore_index=True)
    for (v,bp),g in fills.groupby(['venue','bp']):
        for mode,h in g.groupby('mode'):
            h[['coin','day','amount','partial','minutes','net','fees','funding','negative']].to_csv(
                HERE/f'{v}_{mode}_{bp}.csv',float_format='%.10f',index=False)
    pd.DataFrame(matched).to_csv(HERE/'coverage.csv',index=False,float_format='%.10f')
    attribution(fills)
    execution(fills)
    t,p=test_matrix(np.column_stack(vectors))
    history=pd.read_csv(ROOT/'ok65/family.csv')[['id','p']]
    if len(history)!=104 or len(names)!=8: raise ValueError('family')
    fam=pd.concat([history,pd.DataFrame(dict(id=names,p=p))],ignore_index=True)
    fam['holm112']=holm(fam.p.to_numpy())
    for i,name in enumerate(names):
        a,b=[r for r in summary if r['venue']+'-'+r['mode']==name]
        adj=fam.holm112.iloc[104+i]
        a.update(t=t[i],p=p[i],holm112=adj,bonf=min(1.,112*p[i]),
            statistical_pass=bool(t[i]>3 and adj<=.05 and 112*p[i]<=.05 and b['ex5']>0 and
              all(r['n']>=100 and min(r['early'],r['late'])>0 and r['dd_pct']<15 and
                  not r['liquidations'] and not r['halted'] for r in (a,b))))
    fam.to_csv(HERE/'family.csv',index=False,float_format='%.11f')
    df=pd.DataFrame(summary)
    df.to_csv(HERE/'results.csv',index=False,float_format='%.11f')
    print(df[['venue','mode','bp','n','net','dd_pct','ex5','top5_pct','blocked','capped','t','holm112']].round(3).to_string(index=False))

def attribution(fills):
    rows=[]
    for (v,bp),g in fills.groupby(['venue','bp']):
        a=g[g['mode']=='funding']
        b=g[g['mode']=='phase']
        pairs=a.merge(b,on=['coin','day','negative'],validate='one_to_one')
        if len(pairs)!=len(a) or len(pairs)!=len(b): raise ValueError('unmatched phase')
        for neg,h in pairs.groupby('negative'):
            direct=h.net_y*h.amount_x/h.amount_y-h.net_x
            if neg and direct.abs().max()>1e-8: raise ValueError('phase mismatch')
            rows.append(dict(venue=v,bp=bp,negative=neg,n=len(h),halved=h.partial_x.count(),
                funding=h.net_x.sum(),phase=h.net_y.sum(),direct=direct.sum(),
                size_effect=h.net_y.sum()-h.net_x.sum()-direct.sum()))
    pd.DataFrame(rows).to_csv(HERE/'phase.csv',index=False,float_format='%.10f')

if __name__=='__main__': run()
