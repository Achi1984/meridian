"""Offline Binance-calendar OKX study. Run from scripts/m1510."""
import sys,json
from pathlib import Path
from types import SimpleNamespace
import pandas as pd
import numpy as np
from calendar15 import build
sys.path.insert(0,'../m1505')
from run15 import prepare,account,decode,event,sell
from check1510.reference import calendar

def archive(path):
    out={}
    for i in range(8):
        with (path/f'ok{i}.jsonl').open() as fp:
            for x in map(json.loads,fp):
                if x['coin'] in out: raise ValueError('duplicate')
                out[x['coin']]=x
    return out

def walk(x):
    if not x.get('book'):return None,'no_snapshot'
    if not x.get('factor'):return None,'no_factor'
    delay,bids,ask=x['book']
    if not 0<=delay<=60000 or not bids:return None,'delay'
    levels=[(float(p),float(v)*x['factor']) for p,v,*_ in bids]
    top=levels[0][0]
    if not top<float(ask[0]) or any(not np.isfinite(p*v) or min(p,v)<=0 for p,v in levels) or any(p<=q for (p,_),(q,_) in zip(levels,levels[1:])):
        return None,'invalid'
    left=250.
    qty=0.
    for i,(p,v) in enumerate(levels,1):
        amount=min(left,p*v)
        qty+=amount/p
        left-=amount
        if left<=1e-10:break
    if left>1e-10:return None,'thin'
    fill=250/qty
    # Guard against float roundoff at an exact level boundary.
    np.testing.assert_allclose(sell(levels,qty*(1-1e-12)),fill,rtol=1e-9,atol=0)
    return dict(delay=delay,bid=top,fill=fill,levels=i,qty=qty,impact_bp=1e4*(1-fill/top)),'ok'

def reprice(row,book,x):
    r,a,f,s,h=row
    px=book['fill']
    rate=x['rates'][0]
    adjust=rate[2]*rate[3]/r.entry if 0<rate[1]<=book['delay'] else 0
    f=f.copy()
    f[1:]-=adjust
    b=a.copy()
    # Do not use the pre-fill open for gap execution or marking.
    b[0,0]=px
    return SimpleNamespace(**{**vars(r),'entry':px}),b,f*r.entry/px,s,h

def accounts(group,model,rows,out,ledger):
    rows=sorted(rows,key=lambda y:(y[-1],-y[0].volume,y[0].coin))
    for omit in (False,True):
        for bp,slip in [(7,0),(14,0),(14,50)]:
            if not any(not omit or not r.day.startswith('2025') for r,*_ in rows):
                continue
            z,m=account(rows,'fixed',bp,slip,omit)
            out.append(dict(group=group,model=model,**m))
            if not omit and bp==7 and group in ('confirmed','all'):
                z.to_csv(group+'_'+model+'.csv',index=False,float_format='%.8f')
                ledger[group,model]=z

def run(root,late,hour,old,new):
    x=build()
    oldraw=archive(old)
    raw=archive(new)
    assert set(raw)==set(x[x.status=='prior'].coin)
    assert set(oldraw)==set(x[x.status!='unmapped'].coin)
    bn={r.coin:(r,a,f,s,h) for r,a,f,s,h in prepare(root,late,hour) if r.age==30}
    original,ok,filled,report={},{},{},[]
    for r in x[x.status!='unmapped'].itertuples():
        c=r.coin
        ref=calendar(str(r.bn_start.date()),r.launch)
        assert tuple(ref)==(r.earliest_d30,r.ok_age,r.status)
        base,prior_status=decode(r,oldraw[c])
        if base:original[c]=base
        rec=dict(coin=c,confirmed=int(r.official),age=r.ok_age,signal=r.signal,own=r.day,
                 order='ok_first' if r.ok_age>30 else 'same' if r.ok_age==30 else 'bn_first',
                 own_status=prior_status,market=r.status,book='unavailable')
        report.append(rec)
        if r.status!='prior':continue
        row,status=decode(SimpleNamespace(day=r.signal,coin=c),raw[c])
        rec['market']=status
        if not row:continue
        assert bn[c][0].day==r.signal
        row[0].volume=bn[c][0].volume
        row[0].age=int(r.ok_age)
        ok[c]=row
        rec.update(ok_open=row[0].entry,bn_open=bn[c][0].entry,
                   ok_net=event(row),bn_net=event(bn[c]),delayed=any(q[1]>0 for q in raw[c]['rates']))
        bid,rec['book']=walk(raw[c])
        if bid:
            filled[c]=reprice(row,bid,raw[c])
            rec.update(**bid,book_net=event(filled[c]),open_cost_bp=1e4*(1-bid['fill']/row[0].entry))
    p=pd.DataFrame(report)
    p.to_csv('events.csv',index=False,float_format='%.10f')
    print(pd.crosstab([p.confirmed,p.market],p.book))
    stats=[]
    ledger={}
    for group,frame in [('confirmed',p[p.confirmed==1]),('all',p)]+list(p.groupby('order')):
        selected=set(frame.coin)&set(ok)
        if not selected:continue
        both=selected&set(filled)
        matched=selected&set(original)
        earliest={c:original[c] if original[c][-1]<ok[c][-1] else ok[c] for c in matched}
        for name,ids,data in [('binance',selected,bn),('open',selected,ok),('paired',both,ok),
                              ('book',both,filled),('own',matched,original),('first',matched,earliest),
                              ('signal',matched,ok)]:
            accounts(group,name,[data[c] for c in ids],stats,ledger)
    t=pd.DataFrame(stats)
    t.to_csv('results.csv',index=False,float_format='%.6f')
    s=t[(~t.omit)&(t.bps==7)].set_index(['group','model'])[['n','net','dd','ex5weeks']]
    for name,bp,slip,omit,key in [('double',14,0,False,'net'),('ex2025',7,0,True,'net'),('stress',14,0,True,'ex5weeks'),('severe',14,50,True,'ex5weeks')]:
        s[name]=t[(t.omit==omit)&(t.bps==bp)&(t.slip==slip)].set_index(['group','model'])[key]
    s.to_csv('summary.csv',float_format='%.6f')
    print(s.loc[['confirmed','all']].round(2).to_string())
if __name__=='__main__':
    run(*map(Path,sys.argv[1:]))
