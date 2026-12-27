"""RE62–63. Independent sleeves, close proxies, USD. Run after fetch.py."""
from pathlib import Path
import hashlib
import subprocess
import pandas as pd
import numpy as np

ASSETS=['QQQ','SPY','GLD','BTC']
BTC_URL='https://raw.githubusercontent.com/coinmetrics/data/f1a36afb962731c387bb03982758ab0103063da5/csv/btc.csv'
BTC_HASH='06495ff8e643432e6948b7b4686ce44fc106217287dabdc1b38351d9ddec46c3'


def load():
    p=Path('rotbtc.csv')
    if not p.exists():
        p.write_bytes(subprocess.check_output(['curl','-fsSL','--retry','2',BTC_URL]))
    if hashlib.sha256(p.read_bytes()).hexdigest()!=BTC_HASH:
        raise ValueError('BTC digest')
    btc=pd.read_csv(p,index_col=0,parse_dates=True).PriceUSD.loc['2014':'2026-05-23']
    a=pd.read_parquet('prices.parquet',columns=['date','ticker','adj_close'],
        filters=[('ticker','in',['GLD','SLV','SPY','QQQ']),('date','>=',pd.Timestamp('2014-01-01')),
                 ('date','<=',pd.Timestamp('2026-11-30'))])
    px=a.pivot(index='date',columns='ticker',values='adj_close').sort_index()
    if not (px>0).all().all() or not (btc>0).all() or not btc.index.is_unique:
        raise ValueError('missing or invalid prices')
    px['BTC']=btc.reindex(px.index)
    if px.BTC.loc[:'2026-05-22'].isna().any(): raise ValueError('BTC coverage')
    return px


def trend(px,symbol):
    x=px[symbol]
    return (x>x.rolling(200).mean()).map({True:symbol,False:'cash'}).shift(1)


def rotate(px):
    # First day of a new month reveals the previous month-end.
    ret=px[ASSETS].pct_change(126,fill_method=None)
    rank=ret.fillna(-np.inf)
    winner=rank.idxmax(axis=1).where(rank.max(axis=1)>0,'cash')
    month=px.index.to_series().dt.to_period('M')
    return winner.shift(1).where(month!=month.shift()).shift(1).ffill().fillna('cash')


def price_terms(symbol,stress):
    return (0.001*stress,0.) if symbol=='BTC' else (.0003*stress,.35*stress)


def adjusted_open():
    df=pd.read_parquet('prices.parquet',columns=['date','ticker','open','close','adj_close'],
        filters=[('ticker','in',['GLD','SLV']),('date','>=',pd.Timestamp('2014-01-01')),
                 ('date','<=',pd.Timestamp('2026-11-30'))])
    df['price']=df.open*df.adj_close/df.close
    a=df.pivot(index='date',columns='ticker',values='price').sort_index()
    if not np.isfinite(a.values).all() or not (a>0).all().all():
        raise ValueError('invalid adjusted opens')
    return a


def replay(px,target,start_cash,stress,opens=None):
    held='cash'
    cash=start_cash
    equity=[]
    ledger=[]
    for i,(date,want) in enumerate(target.items()):
        execpx=opens if opens is not None else px
        if i==len(px)-1:
            if want==held: execpx=px
            want='cash'
        if held!=want:
            sold_btc=held=='BTC'
            if held!='cash':
                fee,fixed=price_terms(held,stress)
                cash=q*execpx.at[date,held]*(1-fee)-fixed
                ledger.append((held,entry,date,cash-basis))
                held='cash'
            # US close precedes the UTC end-of-day BTC valuation.
            if want!='cash' and not sold_btc:
                held=want
                fee,fixed=price_terms(held,stress)
                entry,basis=date,cash
                q=(cash-fixed)/((1+fee)*execpx.at[date,held])
                cash=0.
        equity.append(cash if held=='cash' else q*px.at[date,held])
    a=np.asarray(equity)
    assert np.isfinite(a).all() and (a>0).all()
    assert abs(a[-1]-start_cash-sum(r[3] for r in ledger))<1e-6
    return a,ledger


def stats(curve,trades):
    p=pd.Series([r[3] for r in trades],dtype=float)
    week=p.groupby([r[2].strftime('%G-%V') for r in trades]).sum() if len(p) else p
    net=curve[-1]-1000
    dd=(1-curve/np.maximum.accumulate(np.maximum(1000,curve))).max()*100
    def drop(x): return net-x.clip(lower=0).nlargest(5).sum()
    return len(p),net,dd,drop(p),drop(week)


def main():
    px=load()
    metals_open=adjusted_open()
    rows=[]
    journal=[]
    for symbol in ['GLD','SLV','mix']:
        prices=px.loc[:'2026-05-22'] if symbol=='mix' else px
        rule=rotate(prices) if symbol=='mix' else trend(prices,symbol)
        assets=ASSETS if symbol=='mix' else [symbol]
        for era,start,end in [('early','2015','2019'),('late','2020','2026')]:
            d=prices.loc[start:end]
            opens=metals_open.loc[d.index] if symbol!='mix' else None
            for stress in [1,2]:
                for strategy in ['hold','rotation' if symbol=='mix' else 'sma200']:
                    if strategy=='hold':
                        parts=[replay(d,pd.Series(a,index=d.index),1000/len(assets),stress,opens) for a in assets]
                    else:
                        parts=[replay(d,rule.loc[d.index],1000,stress,opens)]
                    curve=np.sum([p[0] for p in parts],axis=0)
                    trades=[r for p in parts for r in p[1]]
                    key=(symbol,era,stress,strategy)
                    journal.extend((*key,*r) for r in trades)
                    rows.append((*key,d.index[0],d.index[-1],*stats(curve,trades)))
    df=pd.DataFrame(rows,columns='market era stress rule start end n net dd_pct no5 no5weeks'.split())
    df.to_csv('rot_scores.csv',index=False,float_format='%.6f')
    df['cost']=df.stress.map({1:'base',2:'stress'})
    df['model']=df.market.map({'GLD':'RE62_GLD','SLV':'RE62_SLV','mix':'RE63_mix'})+'_'+df.rule
    df['era model cost n net dd_pct no5 no5weeks'.split()].to_csv('rot_summary.csv',index=False,float_format='%.6f')
    j=pd.DataFrame(journal,columns='market era stress rule symbol entry exit net'.split())
    j['exit_month']=j.exit.dt.strftime('%Y-%m')
    j.to_csv('rot_trades.csv',index=False,float_format='%.8f')
    print(df.round(2).to_string(index=False))


if __name__=='__main__': main()
