"""Historical diagnostics only. No imputed prices where book evidence is incomplete."""
import pandas as pd
import numpy as np
from replay75 import ROOT,weekly,holm,test_matrix,MODES
KEY=['venue','coin','day','minute']
RUN=['venue','bp','mode']

def depth():
    book=pd.concat([pd.read_csv(f'asks{i}.csv') for i in range(8)],ignore_index=True)
    retry=pd.concat([pd.read_csv(f'retry{i}.csv') for i in range(4)],ignore_index=True)
    # Keep successful primary quotes and fill only genuine gaps from the alternate path.
    key=KEY[1:]
    if retry.duplicated(key).any() or book.duplicated(key).any(): raise ValueError('duplicate L2')
    if not set(map(tuple,retry[key].values))<=set(map(tuple,book[key].values)): raise ValueError('scope')
    book=pd.concat([book,retry]).sort_values('ts_ms',na_position='last').drop_duplicates(key)
    scale=pd.read_csv('scale.csv')
    known={s.split()[0] for s in (ROOT/'ok60/archives.sha256').read_text().splitlines()}
    if not set(scale.sha)<=known: raise ValueError('unknown scale')
    book=book.merge(scale,on=KEY[1:],validate='one_to_one',how='left')
    book['venue']='OKX'
    book['age_sec']=(pd.to_datetime(book.day,utc=True).map(lambda x:x.timestamp())+book.minute*60-book.ts_ms/1000)
    book['best_units']=book.ask_contracts*book.factor
    book['spread_bp']=20000*(book.ask-book.bid)/(book.ask+book.bid)
    bands=pd.read_csv('bands.csv').assign(venue='Binance')
    data=pd.concat([book,bands],ignore_index=True)
    if not data.age_sec.dropna().between(0,300,inclusive='right').all(): raise ValueError('quote clock')
    if not book.spread_bp.dropna().gt(0).all(): raise ValueError('crossed')
    if not data.set_index(KEY).index.is_unique: raise ValueError('duplicate')
    return data

def evaluate(a,b):
    b=b.merge(depth(),how='left',on=KEY,validate='many_to_one',indicator=True)
    if not (b._merge=='both').all(): raise ValueError('missing job')
    b['participation']=100*b.paid/b.prior.where(b.prior>0)
    b['fits']=b.units<=b.best_units
    # Alternative cost scenario: replace 5bp exit slippage by the preceding ask
    # and keep 5bp fees. No improvement on stop prices. No inferred Binance asks.
    buy=np.where(b.stop,np.maximum(b.price,b.ask),b.ask)
    b['change']=(b.paid*1.001-b.units*buy*1.0005).where(b.fits)
    diag=[]
    for (v,m),f in b[b.bp==10].groupby(['venue','mode']):
        diag.append(dict(venue=v,mode=m,buys=len(f),known=f.participation.count(),
            over1=(f.participation>1+1e-9).sum(),max_pct=f.participation.max(),
            book=(f.ask1.notna()|f.ask.notna()).sum(),median_age=f.age_sec.median(),
            ask1_over=(f.paid>f.ask1).sum() if v=='Binance' else None,
            spread_median=f.spread_bp.dropna().median() if v=='OKX' else None,
            fits=f.fits.sum() if v=='OKX' else None,small=(f.paid<5-1e-8).sum()))
    pd.DataFrame(diag).to_csv('depth.csv',index=False)
    subset=b[(b.venue=='OKX')&(b.bp==10)]
    pairs=subset.groupby(['coin','day','mode']).agg(complete=('fits','all'),change=('change','sum')).reset_index()
    matched=a[(a.venue=='OKX')&(a.bp==10)].merge(pairs,on=['coin','day','mode'],validate='one_to_one')
    matched['ask_net']=matched.net+matched.change
    common=matched.groupby(['coin','day']).complete.transform('all')
    matched[common].groupby('mode').agg(n=('coin','size'),model=('net','sum'),ask_net=('ask_net','sum')).to_csv('paired_ask.csv')
    rows=[]
    for mode in MODES[1:]:
        control=matched[(matched['mode']=='instant')&matched.complete]
        alt=matched[(matched['mode']==mode)&matched.complete]
        z=control.merge(alt,on=['coin','day'],suffixes=('_control','_alt'),validate='one_to_one')
        rows.append(dict(mode=mode,n=len(z),control=z.ask_net_control.sum(),variant=z.ask_net_alt.sum(),
            delta=(z.ask_net_alt-z.ask_net_control).sum(),model_delta=(z.net_alt-z.net_control).sum()))
    pd.DataFrame(rows).to_csv('ask_delta.csv',index=False)
    summary=[]; vectors=[]; names=[]
    for (v,bp,m),f in a.groupby(RUN):
        w=weekly(f.day,f.net)
        d=weekly(f.day,f.delta)
        active=f.delta.abs()>1e-8
        summary.append(dict(venue=v,bp=bp,mode=m,n=len(f),net=f.net.sum(),delta=f.delta.sum(),
            changed=active.sum(),helped=(f.delta>1e-8).sum(),fees=f.fees.sum(),funding=f.funding.sum(),
            ex5=w.sum()-sum(sorted(w.clip(min=0))[-5:]),delta_ex5=d.sum()-sum(sorted(d.clip(min=0))[-5:]),
            early=f.net[f.day<'2023-12-27'].sum(),late=f.net[f.day>='2024-01-01'].sum(),approved=False))
        if bp==10 and m!='instant':
            vectors.append(w)
            names.append(v+'-'+m)
    t,p=test_matrix(np.column_stack(vectors))
    history=pd.read_csv(ROOT/'ok70/family.csv')[['id','p']]
    if len(history)!=112 or len(names)!=8: raise ValueError('test family')
    fam=pd.concat([history,pd.DataFrame(dict(id=names,p=p))],ignore_index=True)
    fam['holm120']=holm(fam.p.to_numpy())
    for i,name in enumerate(names):
        r,s=[row for row in summary if row['venue']+'-'+row['mode']==name]
        r.update(t=t[i],p=p[i],holm120=fam.holm120.iloc[112+i],bonf=min(1.,120*p[i]))
    fam.to_csv('family.csv',index=False,float_format='%.11f')
    df=pd.DataFrame(summary)
    df.to_csv('results.csv',index=False,float_format='%.10f')
    for v in ['OKX','Binance']:
        for bp in [10,20]:
            trades=a[(a.venue==v)&(a.bp==bp)]
            for j in range(0,len(trades),300):
                trades.iloc[j:j+300].to_csv(f'{v}_{bp}_{j//300}.csv',index=False,float_format='%.10f')
    print(df[['venue','bp','mode','net','delta','ex5','changed','helped','t','holm120']].round(4).to_string(index=False))

if __name__=='__main__':
    evaluate(pd.read_csv('trade.tmp'),pd.read_csv('leg.tmp'))
