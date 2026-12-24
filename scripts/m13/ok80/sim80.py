"""Fixed cohort #2390. Rounded-entry stresses are not exchange filters."""
from pathlib import Path
import math,sys
import numpy as np
import pandas as pd
HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
sys.path.insert(0,str(ROOT/'ok75'))
from replay75 import inputs,signals_ok,run50,weekly,holm,test_matrix,slices
from independent80.reference import sweep
MODES=('instant','equal','liquid','bundle')
KEY=['venue','coin','day','bp','mode']

def floor_step(q,step):
    if not (math.isfinite(q) and q>=0 and math.isfinite(step) and step>=0):
        raise ValueError('grid')
    if not step: return q
    lots=q/step
    n=round(lots)
    return (n if abs(lots-n)<1e-10 else math.floor(lots))*step

def bundle(schedule,end,price,step):
    """Carry outstanding instructions to the next planned execution or deadline."""
    total=math.fsum(q for _,q in schedule)
    remaining=total
    pending=0.
    out=[]
    for j,q in schedule:
        pending+=q
        if j==end: break
        take=floor_step(pending,step)
        if abs(pending-remaining)<=1e-10*total: take=remaining
        if take*price[j]<5 or (remaining-take)*price[j]<5 and take<remaining: continue
        if take>remaining: raise ValueError('excess')
        out.append((j,take))
        pending-=take
        remaining-=take
        if remaining==0: break
    if remaining>0: out.append((end,remaining))
    if abs(math.fsum(q for j,q in out)-total)>1e-9*total: raise ValueError('quantity')
    return out

def fills(observed=False):
    raw=inputs()
    ok,_=signals_ok()
    sig={('OKX',s.coin,str(s.day)):(s.stop,s.funding) for s in ok}
    for s in run50.setup(run50.inputs(),'funding','normal'):
        sig['Binance',s.coin,str(s.day)]=s.stop,s.funding
    pre=pd.read_csv('pre.csv').set_index('coin')
    known={s.split()[0] for s in (ROOT/'ok60/archives.sha256').read_text().splitlines()}
    if not set(pre.sha)<=known: raise ValueError('archive mismatch')
    for s in pd.read_csv(ROOT/'ok75/scale.csv').itertuples():
        if not math.isclose(pre.loc[s.coin,'factor'],s.factor): raise ValueError(s.coin)
    if observed:
        grids=pd.concat([pd.read_csv(f'grid{i}.csv') for i in range(4)]).set_index('coin')
    rows=[];legs=[]
    for v in (['Binance'] if observed else ['OKX','Binance']):
        for bp in [10,20]:
            cohort=pd.read_csv(ROOT/f'ok70/{v}_both_{bp}.csv')
            for r in cohort.itertuples():
                k=v,r.coin,r.day
                (t,fill,why),carry=sig[k]
                if r.minutes!=t or not '2021-12-01'<=r.day<='2026-11-25': raise ValueError(k)
                px,prior,_=raw[k]
                p=px[:7201].copy()
                p[t]=p[0]*fill
                step=float(pre.loc[r.coin,'factor']) if v=='OKX' else 0.
                if observed:
                    step=float(grids.loc[r.coin,'step'])
                    if not math.isfinite(step): continue
                units=floor_step(r.amount/p[0],step)
                amount=units*p[0]
                partial=None if pd.isna(r.partial) else int(r.partial)
                if amount<=0: raise ValueError('zero entry')
                for m in MODES:
                    kind='liquid' if m=='bundle' else m
                    buys=slices(units,p,prior[1:],t,partial,kind)
                    if m=='bundle': buys=bundle(buys,t,p,step)
                    key=dict(venue=v,coin=r.coin,day=r.day,bp=bp,mode=m)
                    cost=fund=0.
                    for j,q in buys:
                        cost+=q*p[j]
                        fund+=q*p[0]*carry[j]
                        legs.append(dict(**key,minute=j,units=q,paid=q*p[j],price=p[j],
                            stop=(j==t and why=='stop'),step=step,prior=prior[j],
                            small=q*p[j]<5,offgrid=bool(step and abs(q/step-round(q/step))>1e-7)))
                    fees=(cost+amount)*bp/10000
                    net=amount-cost-fees+fund
                    if m=='instant':
                        if not math.isclose(net*r.amount/amount,r.net,abs_tol=1e-7): raise ValueError(k)
                        base=net
                    rows.append(dict(**key,amount=amount,entry_cut=r.amount-amount,net=net,
                        delta=net-base,funding=fund,fees=fees,small_entry=amount<5))
    return pd.DataFrame(rows),pd.DataFrame(legs)

def summarize(a,b):
    rows=[]; vectors=[]; names=[]
    for (v,bp,m),f in a.groupby(['venue','bp','mode']):
        z=b[(b.venue==v)&(b.bp==bp)&(b['mode']==m)]
        w=weekly(f.day,f.net)
        rows.append(dict(venue=v,bp=bp,mode=m,n=len(f),net=f.net.sum(),delta=f.delta.sum(),
            ex5=w.sum()-sum(sorted(w.clip(min=0))[-5:]),legs=len(z),small=z.small.sum(),
            small_entry=f.small_entry.sum(),offgrid=z.offgrid.sum(),over1=(z.paid>z.prior*.01+1e-9).sum(),
            entry_cut=f.entry_cut.sum(),approved=False))
        if m=='bundle' and bp==10:
            vectors.append(w)
            names.append(v+'-bundle')
    t,p=test_matrix(np.column_stack(vectors))
    history=pd.read_csv(ROOT/'ok75/family.csv')[['id','p']]
    if len(history)!=120 or len(names)!=2: raise ValueError('family')
    fam=pd.concat([history,pd.DataFrame(dict(id=names,p=p))],ignore_index=True)
    fam['holm122']=holm(fam.p.to_numpy())
    for i,name in enumerate(names):
        r=next(r for r in rows if r['venue']+'-'+r['mode']==name and r['bp']==10)
        r.update(t=t[i],p=p[i],holm122=fam.holm122.iloc[120+i],bonf=min(1.,122*p[i]))
    fam.to_csv('family.csv',index=False,float_format='%.11f')
    df=pd.DataFrame(rows)
    df.to_csv('results.csv',index=False,float_format='%.10f')
    print(df.round(3).to_string(index=False))
    for (v,bp),f in a.groupby(['venue','bp']):
        for i in range(0,len(f),250):
            f.iloc[i:i+250].to_csv(f'{v}_{bp}_{i//250}.csv',index=False,float_format='%.10f')

if __name__=='__main__':
    a,b=fills()
    a.to_csv('trades.tmp',index=False)
    b.to_csv('legs.tmp',index=False)
    summarize(a,b)
