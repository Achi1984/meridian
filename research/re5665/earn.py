"""RE61: SEC 8-K date and next-session reaction. Exploratory, six surviving names."""
import hashlib
from pathlib import Path
import numpy as np
import pandas as pd

TICKERS='AAPL MSFT AMZN GOOGL META NVDA'.split()
ERAS={'early':('2015-01-01','2019-12-31'),'late':('2020-01-01','2026-11-30')}
FEES={'base':(.0005,.35),'stress':(.001,.7)}
SHA='d078a56d7b1c36ebe5119023adc65dbce778eabf29304529607d8be417e6b395'


def load_data():
    file=Path('prices.parquet')
    with file.open('rb') as stream:
        assert hashlib.file_digest(stream,'sha256').hexdigest()==SHA
    src=pd.read_parquet(file,filters=[('ticker','in',TICKERS),
        ('date','>=',pd.Timestamp('2015-01-01')),('date','<=',pd.Timestamp('2026-11-30'))])
    px=src.pivot(index='date',columns='ticker',values=['open','close','dividends'])
    assert len(px)==2995 and np.isfinite(px.values).all()
    assert (px.open>0).all().all() and (px.close>0).all().all()
    filings=pd.read_csv('earn_events.csv',parse_dates=['filing']).query("status=='include'").copy()
    accepted=pd.to_datetime(filings.accepted,utc=True).dt.tz_convert('America/New_York')
    assert (accepted.dt.tz_localize(None).dt.normalize()==filings.filing).all()
    assert len(filings)==288 and filings.filing.between('2015-01-01','2026-11-30').all()
    return px,filings


def dates(index,t):
    first=index.searchsorted(t,side='right')
    if first==0 or first+6>=len(index):
        raise ValueError('incomplete window')
    return first,first+1,first+6


def account(px,filings,era,model,cost):
    start,end=ERAS[era]
    d=px.loc[start:end]
    rate,fixed=FEES[cost]
    curve=np.zeros((len(d),len(TICKERS)))
    logs=[]
    for col,ticker in enumerate(TICKERS):
        cash=1000/len(TICKERS)
        free=0
        events=filings[(filings.ticker==ticker)&filings.filing.between(start,end)]
        for t in events.filing.sort_values():
            s,i,j=dates(d.index,t)
            pos=d.close[ticker].iat[s]>d.close[ticker].iat[s-1]
            if model=='earn-positive' and not pos:
                continue
            assert free<=i and cash>fixed
            entry=d.open[ticker].iat[i]
            exit_=d.open[ticker].iat[j]
            qty=(cash-fixed)/(entry*(1+rate))
            # Split-adjusted prices. Gross dividends credited on ex-date.
            div=d.dividends[ticker].iloc[i+1:j+1].to_numpy()
            curve[free:i,col]=cash
            curve[i:j,col]=qty*(d.close[ticker].iloc[i:j].to_numpy()+np.r_[0,div[:-1].cumsum()])
            value=qty*(exit_*(1-rate)+div.sum())-fixed
            logs.append((era,model,cost,ticker,t,d.index[s],d.index[i],d.index[j],value-cash))
            cash=value
            free=j
        curve[free:,col]=cash
    equity=curve.sum(axis=1)
    log=pd.DataFrame(logs,columns='era model cost ticker filing signal entry exit pnl'.split())
    dd=max(1-equity/np.maximum.accumulate(np.maximum(1000,equity)))*100
    net=equity[-1]-1000
    assert abs(net-log.pnl.sum())<1e-8
    weeks=log.groupby(log.exit.dt.to_period('W-SUN')).pnl.sum()
    def drop(x):
        return net-x.clip(lower=0).nlargest(5).sum()
    return (era,model,cost,len(log),net,dd,drop(log.pnl),drop(weeks)),log


def run():
    px,filings=load_data()
    rows,logs=[],[]
    for era in ERAS:
        for model in ('earn-positive','earn-all'):
            for cost in FEES:
                row,log=account(px,filings,era,model,cost)
                rows.append(row)
                logs.append(log)
    pd.DataFrame(rows,columns='era model cost n net dd_pct no5 no5weeks'.split()).to_csv(
        'earn_scores.csv',index=False,float_format='%.8f')
    pd.concat(logs).to_csv('earn_trades.csv',index=False,float_format='%.8f')


if __name__=='__main__':
    run()
