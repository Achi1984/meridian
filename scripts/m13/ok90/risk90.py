"""Offline risk reconstruction for #2396. All timestamps in UTC."""
from pathlib import Path
import sys
import numpy as np
import pandas as pd
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'ok85'))
from replay85 import inputs, signals_ok, run50
START=pd.Timestamp('2021-12-01')
END=pd.Timestamp('2026-12-01')
N=int((END-START).total_seconds()/60)

def save(rows,name):
    pd.DataFrame(rows).to_csv(name+'.csv',index=False,float_format='%.10g')

def stamps(i):
    return str(START+pd.Timedelta(minutes=int(i)))

def curve(px,carry,bp,tranches):
    """Tranches close at end with funding up to and including that minute."""
    eq=np.zeros(len(px))
    exposure=np.zeros(len(px))
    fee=bp/10000
    for end,units,exit_px in tranches:
        if not (0<end<len(px) and units>0 and exit_px>0): raise ValueError('bad leg')
        eq[:end]+=units*(px[0]*(1-fee+carry[:end])-px[:end])
        eq[end:]+=units*(px[0]*(1-fee+carry[end])-exit_px*(1+fee))
        exposure[:end]+=units*px[:end]
    if not np.isfinite(eq).all() or not np.isfinite(exposure).all(): raise ValueError('bad mark')
    return eq,exposure

def overlaps(a):
    rows=[]
    for coin,g in a.groupby('coin'):
        if len(g)==1: continue
        if len(g)!=2 or g.venue.nunique()!=2: raise ValueError(coin)
        start=max(g.start)
        end=min(g.end)
        rows.append(dict(coin=coin,minutes=max(0,end-start),same_week=g.week.nunique()==1,
                         both_lost=(g.net<0).all(),net=g.net.sum()))
    return pd.DataFrame(rows)

def portfolio(name,bp,a,prices,sig):
    from independent90.reference import drawdown
    changes=np.zeros(N)
    gross=np.zeros(N)
    count=np.zeros(N,dtype=np.int32)
    rows=[];legs=[]
    for r in a.itertuples():
        k=r.venue,r.coin,r.day
        (end,fill,why),carry=sig[k]
        start=int((pd.Timestamp(r.day)-START).days)*1440
        if not 0<=start<start+end<N or end!=r.minutes: raise ValueError(k)
        px,prior,_=prices[k]
        px=px[:end+1]
        parts=[]
        if r.partial_lots:
            t=int(r.partial)
            if not 0<t<end: raise ValueError(k)
            parts.append((t,r.partial_lots*r.step,px[t]))
        parts.append((end,r.end_lots*r.step,px[0]*fill))
        eq,exp=curve(px,carry,bp,parts)
        if abs(eq[-1]-r.net)>1e-6 or abs(exp[0]-r.amount)>1e-6: raise ValueError(k)
        changes[start]+=eq[0]
        changes[start+1:start+end+1]+=np.diff(eq)
        gross[start:start+end+1]+=exp
        count[start:start+end]+=1
        day=pd.Timestamp(r.day)
        rows.append(dict(coin=r.coin,venue=r.venue,start=start,end=start+end,
                         week=str((day-pd.Timedelta(days=day.weekday())).date()),net=r.net))
        for t,q,p in [(0,r.lots*r.step,px[0])]+parts:
            legs.append(dict(venue=r.venue,coin=r.coin,day=r.day,minute=t,
                kind='entry' if t==0 else 'exit' if t==end else 'partial',
                price=p,units=q,step=r.step,prior=prior[t]))
    equity=1000+changes.cumsum()
    peak=np.maximum.accumulate(equity)
    dd=100*(1-equity/peak)
    i=int(dd.argmax())
    # No drawdown changes between marks. Retain the initial equity for the reference.
    if abs(drawdown([1000.]+equity[changes!=0].tolist())-dd[i])>1e-7: raise ValueError('reference')
    if abs(equity[-1]-1000-a.net.sum())>1e-5: raise ValueError(name)
    summary=dict(name=name,bp=bp,n=len(a),net=equity[-1]-1000,dd=dd[i],
                 peak=stamps(equity[:i+1].argmax()),trough=stamps(i),
                 max_gross=gross.max(),max_positions=count.max(),max_pct=100*(gross/equity).max(),
                 active_hours=np.count_nonzero(count)/60)
    if name=='Mix':
        frame=pd.DataFrame(rows)
        same=overlaps(frame)
        save(same,'symbols'+str(bp))
        weeks=frame.groupby(['week','venue']).net.sum().unstack()
        both=weeks.dropna()
        loss=both[(both<0).all(axis=1)]
        save([dict(common=len(both),both_loss=len(loss),loss=loss.sum().sum(),
                   overlap=(same.minutes>0).sum(),overlap_net=same.loc[same.minutes>0,'net'].sum(),
                   overlap_both_loss=((same.minutes>0)&same.both_lost).sum())],'common'+str(bp))
        if bp==10:
            f=pd.DataFrame(legs)
            f.to_csv('legs.tmp',index=False)
    return summary

def run():
    prices=inputs()
    ok,_=signals_ok()
    sig={('OKX',s.coin,str(s.day)):(s.stop,s.funding) for s in ok}
    for s in run50.setup(run50.inputs(),'funding','normal'):
        sig['Binance',s.coin,str(s.day)]=s.stop,s.funding
    data=pd.concat([pd.read_csv(ROOT/f'ok85/ledger{i}.csv') for i in range(7)])
    schedules=[]
    for venue in ['OKX','Binance']:
        for bp in [10,20]:
            schedules.append(pd.read_csv(ROOT/f'ok70/{venue}_both_{bp}.csv').assign(venue=venue,bp=bp))
    a=data.query('status=="proxy"').merge(pd.concat(schedules)[['venue','coin','day','bp','minutes','partial']],
          on=['venue','coin','day','bp'],how='left',validate='many_to_one')
    results=[]
    for bp,f in a.groupby('bp'):
        for name in ['Binance','OKX','Mix']:
            subset=f[f.share==.5] if name=='Mix' else f[(f.share==1)&(f.venue==name)]
            results.append(portfolio(name,bp,subset,prices,sig))
    risk=pd.DataFrame(results)
    prior=pd.read_csv(ROOT/'ok85/results.csv')
    risk=risk.merge(prior[['name','bp','net','ex5weeks','holm129']],on=['name','bp'],validate='one_to_one',suffixes=('','_prior'))
    if len(risk)!=6 or not np.allclose(risk.net,risk.net_prior): raise ValueError('ledger')
    save(risk,'risk')
    from liquidity90 import run as liquid
    liquid(pd.read_csv('legs.tmp'))

if __name__=='__main__': run()
