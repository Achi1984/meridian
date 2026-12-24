"""Plan #2393. No order APIs. All weekly values by UTC entry week."""
import numpy as np
import pandas as pd
from replay85 import ROOT, replay, weekly, holm, test_matrix

def save(df,name):
    df.to_csv(name+'.csv',index=False,float_format='%.12g')

def metrics(f):
    series=f.groupby('coin').net.sum().sort_values(ascending=False)
    win=series[series>0]
    w=weekly(f.day,f.net)
    total=series.sum()
    result=dict(n=len(f),coins=len(series),net=total,leader=series.index[0],
                ex5weeks=total-sum(sorted(w.clip(min=0))[-5:]),
                active=int((w!=0).sum()),worst_week=w.min())
    for i in [1,5]:
        top=win.iloc[:i].sum()
        result[f'share{i}']=top/win.sum() if len(win) else np.nan
        result[f'ex{i}coins']=total-top
    return result,w

def study(data):
    if data.verified.any(): raise ValueError('re-audit required')
    for j in range(0,len(data),100):
        save(data.iloc[j:j+100],f'ledger{j//100}')
    active=data[data.status=='proxy'].copy()
    if not ((active.lots==active.partial_lots+active.end_lots)&(active.end_lots>0)&
            (active.amount<=active.target+1e-8)&(active.amount>=5-1e-8)).all():
        raise ValueError('invalid ledger')
    audit=[]; rows=[]; phases=[]; overlap=[]; vectors={}
    for (v,bp,share),a in data.groupby(['venue','bp','share']):
        b=a[a.status=='proxy']
        audit.append(dict(venue=v,bp=bp,share=share,candidates=len(a),verified=0,
            index=sum(a.status=='index'),unknown=sum(a.status=='unknown_grid'),
            below5=sum(a.status=='small'),modeled=len(b),planned=sum(b.planned),
            done=sum(b.partial_lots>0),end_below5=sum(b.small_end==True),
            rounded_away=(b.target-b.amount).sum(),fees=b.fees.sum(),funding=b.funding.sum()))
    for bp,f in active.groupby('bp'):
        base=f[f.share==1]
        mix=f[f.share==.5]
        variants={'Mix':mix}
        for v,a in base.groupby('venue'):
            variants[v]=a
            variants[v+'-SMA']=a[a.sma<0]
            variants[v+'-MOM']=a[a.mom<0]
        for name,a in variants.items():
            result,w=metrics(a)
            rows.append(dict(name=name,bp=bp,**result))
            if bp==10: vectors[name]=w
            if '-' not in name:
                for key,labels in [('btc',a.negative),('year',a.day.str[:4])]:
                    for label,h in a.groupby(labels):
                        phases.append(dict(name=name,bp=bp,group=key,label=label,n=len(h),
                            net=h.net.sum(),without=a.net.sum()-h.net.sum()))
        ok,bn=[mix[mix.venue==v] for v in ['OKX','Binance']]
        x,y=[weekly(h.day,h.net) for h in [ok,bn]]
        mask=(x!=0)&(y!=0)
        overlap.append(dict(bp=bp,ok=ok.net.sum(),binance=bn.net.sum(),
                     symbols=len(set(ok.coin)&set(bn.coin)),common_weeks=sum(mask),
                     loss_both=sum((x<0)&(y<0)),corr=np.corrcoef(x,y)[0,1],
                     corr_common=np.corrcoef(x[mask],y[mask])[0,1] if mask.sum()>1 else np.nan))
    if len(vectors)!=7: raise ValueError('wrong family')
    t,p=test_matrix(np.column_stack(list(vectors.values())))
    history=pd.read_csv(ROOT/'ok80/family.csv')[['id','p']]
    if len(history)!=122: raise ValueError('history')
    tests=pd.DataFrame(dict(id=['85-'+n for n in vectors],p=p))
    fam=pd.concat([history,tests],ignore_index=True)
    fam['holm129']=holm(fam.p.to_numpy())
    stats=pd.DataFrame(dict(name=list(vectors),t=t,p=p,holm129=fam.holm129.to_numpy()[-7:],bp=10))
    summary=pd.DataFrame(rows).merge(stats,on=['name','bp'],how='left',validate='one_to_one')
    for table,name in [(summary,'results'),(fam,'family'),(pd.DataFrame(audit),'audit'),
                       (pd.DataFrame(phases),'phase'),(pd.DataFrame(overlap),'overlap')]:
        save(table,name)

if __name__=='__main__':
    study(replay())
