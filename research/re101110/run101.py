"""Frozen RE101-105, RE110. Run in research/re101110."""
from pathlib import Path
import sys,json,hashlib,subprocess
import numpy as np
import pandas as pd
sys.path.insert(0,'../re91100')
import study91 as s
p = s.p
END='2026-11-30'
CUT='2026-05-22'
MODELS=('cash','static','RE95','RE102','RE103')


def obtain(name,url):
    if not Path(name).exists():
        subprocess.run(['curl','-fsSL','--retry','2','-A','Mozilla/5.0',url,'-o',name],check=True)


def chain(old,new):
    if old.index[-1]!=new.index[0] or not (new>0).all():
        raise ValueError('bad splice')
    full = pd.concat([old,new.iloc[1:]*old.iloc[-1]/new.iloc[0]])
    if not full.index.equals(pd.date_range(old.index[0],END)) or not (full>0).all():
        raise ValueError('calendar')
    return full


def sources():
    obtain('coinbase.csv','https://fred.stlouisfed.org/graph/fredgraph.csv?id=CBBTCUSD')
    obtain('yahoo.json','https://query2.finance.yahoo.com/v8/finance/chart/BTC-USD?period1=1410825600&period2=1796083200&interval=1d')
    f = pd.read_csv('coinbase.csv',index_col=0,parse_dates=True).CBBTCUSD.loc[CUT:END]
    a = json.loads(Path('yahoo.json').read_text())['chart']['result'][0]
    y = pd.Series(a['indicators']['quote'][0]['close'],index=pd.to_datetime(a['timestamp'],unit='s')).loc[CUT:END]
    raw = pd.read_csv('btc.csv',index_col='time',parse_dates=True).PriceUSD.loc['2013':CUT]
    d = hashlib.sha256(pd.concat([f,y],axis=1).to_csv(float_format='%.6f').encode()).hexdigest()
    if d!='81cbe1165276b51bb9da253854d7bfdaf9f91035e64328d778d1fa5412f8c0da':
        raise ValueError('BTC data changed')
    return dict(coinbase=chain(raw,f),yahoo=chain(raw,y))


def flags(px):
    return (px>px.rolling(200).mean()).shift(1,fill_value=False).astype(float)


def factors(a,b):
    v = np.array([np.std(x,ddof=1) for x in (a,b)])
    if len(a)!=252 or len(b)!=252 or not np.isfinite(v).all() or min(v)<=0:
        raise ValueError('risk')
    return v.min()/v


def budget(c,px,first,q):
    # Previous US session's market marks, known before the first US open.
    ret = c.iloc[:,:3].loc[c.index<first].pct_change().tail(252).mean(axis=1)
    btc = px.reindex(c.index[c.index<first]).pct_change().tail(252)
    a = .95*q*ret+.05*btc
    b = .95*q*ret+.05*q*btc
    scale = factors(a,b)
    return scale, np.array([a.std(),b.std()])*np.sqrt(252)*100


def invest(px,rates,etf,targets,fee,scale):
    cash = 50*scale
    reserve = 1000*(1-scale)
    value = fees = peak = 0.
    eq = []
    for i,(day,price) in enumerate(px.items()):
        if i:
            value *= price/px.iloc[i-1]
            cash += p.old.interest(cash,rates[i],1)
            reserve += p.old.interest(reserve,rates[i],1)
        if day in targets:
            value,cash,f = s.trade(value,cash,50*scale*targets[day],fee)
            fees += f
        excess = (value-.05*(etf[i]+reserve+cash+value))/(1-.05*fee)
        cap = min(50*scale,value-max(0.,excess))
        value,cash,f = s.trade(value,cash,0. if i==len(px)-1 else cap,fee)
        fees += f
        total = etf[i]+reserve+cash+value
        peak = max(peak,value/total)
        eq.append(total)
    assert peak<=.050000001
    return pd.Series(eq,index=px.index),fees,100*peak


def period(c,o,r,b,px,start,end,kind):
    dates = c.loc[start:end].index
    plans,levels = s.schedules(c.SPY,dates,b)
    keys = list(levels)
    m = c.index.get_indexer(dates[keys])-1
    _,bread = s.paths(c.SPY,m,b.reindex(c.index[m]).tolist())
    trend = flags(px).loc[dates[keys]].tolist()
    paths = dict(cash=[],static=[1.]*len(keys),RE95=list(levels.values()),RE102=bread,RE103=trend)
    d = s.arrays(c,o,r,dates)
    prices = px.loc[dates[0]:dates[-1]]
    rates = r.reindex(prices.index,method='ffill').values
    equal = kind=='risk'
    scale,vol = budget(c,px,dates[0],levels[0]) if equal else ([1.,1.],[0.,0.])
    if equal:
        np.testing.assert_allclose(scale[0]*vol[0],scale[1]*vol[1],atol=1e-10)
    for lag in (1,2):
        for cost in ('base','stress'):
            for name in (('static','RE95') if equal else MODELS):
                idx = int(name=='RE95')
                k = scale[idx]
                etf,f,_ = s.replay(d,plans,'RE94' if name=='RE102' else 'RE85',cost,lag,950*k)
                targets = {dates[i+lag-1]:q for i,q in zip(keys,paths[name])}
                curve,fee,peak = invest(prices,rates,etf.reindex(prices.index,method='ffill').values,
                                      targets,.001 if cost=='base' else .002,k)
                metrics = p.metric(curve.loc[dates])
                yield (name,cost,lag,*metrics,p.drawdown(np.r_[1000,curve.values]),fee+f,peak,k,vol[idx]*k)


def run():
    c,o,r,_ = p.load()
    b = pd.read_csv('../re5665/breadth.csv',index_col=0,parse_dates=True).breadth
    prices = sources()
    rows = []
    periods = [('main',a,b_) for a,b_ in s.ERAS.values()]+[('new','2026-06-01',END),('control','2020-01-01',CUT)]
    periods += [(kind,str(y)+'-01-01',min(END,str(y)+'-12-31')) for y in range(2015,2027) for kind in ('year','risk')]
    for kind,start,end in periods:
        for src,px in prices.items():
            if src=='yahoo' and not (kind=='main' and end==END):
                continue
            rows.extend((kind,start,end,src,*row) for row in period(c,o,r,b,px,start,end,kind))
    cols = 'kind start end source model cost lag net cagr dd calmar vol no5 dd_calendar fees peak scale forecast'
    df = pd.DataFrame(rows,columns=cols.split())
    assert len(df)==436 and not df.isna().any().any()
    old = pd.read_csv('../re91100/btc_91.csv').query("era=='late'").set_index(['model','cost','lag'])
    for row in df.query("kind=='control' and model in ['RE95','cash','static']").itertuples():
        np.testing.assert_allclose(row.net,old.loc[(row.model,row.cost,row.lag),'net'],rtol=0,atol=1e-6)
    df['passes'] = (df.cagr>=12)&(df.dd<15)&(df.no5>0)
    df.loc[df.kind!='risk','forecast'] = np.nan
    rank = df.query("kind=='main' and source=='coinbase'").groupby('model').agg(
        min_calmar=('calmar','min'),min_cagr=('cagr','min'),max_dd=('dd','max'),worst_daily=('dd_calendar','max'),
        min_no5=('no5','min'),passes=('passes','sum'),cases=('net','size')).sort_values('min_calmar',ascending=False)
    assert rank.cases.eq(8).all()
    rank.to_csv('rank.csv',float_format='%.7f')
    for kind,g in df.groupby('kind'):
        g.to_csv(kind+'.csv',index=False,float_format='%.7f')
    print(rank)


if __name__=='__main__':
    run()
