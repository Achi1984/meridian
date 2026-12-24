"""Reconstruct the only statistical flag from daily opens and raw funding."""
import json
import hashlib
from pathlib import Path
import pandas as pd
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
DAY = pd.Timedelta(days=1)
EXCLUDED = set(('BTC ETH BTCDOM DEFI BLUEBIRD FOOTBALL UST USTC USDC TUSD USDE USDP '
                'FDUSD USDS USD1 BUSD DAI FRAX USDD PYUSD RLUSD XAU XAG XPT XPD PAXG XAUT '
                'GOLD SILVER CL BZ WTI BRENT COPPER NATGAS USOIL UKOIL SPX500 NAS100 SPY QQQ '
                'AAPL TSLA GOOGL GOOG MSFT NVDA META PLTR AMZN AMD MSTR COIN INTC HOOD '
                'AVGO ORCL CRCL MU NFLX TSM BABA XOM HYPEINDEX EUR GBP JPY AUD').split())
EXCLUDED.update(Path(__file__).with_name('noncrypto.txt').read_text().split())


def settlement(raw, price):
    events = [r for r in raw if 0<=r[0]<=120]
    if not events or events[0][0]!=0 or events[-1][0]!=120:
        return np.nan
    total = 0
    prev = 0
    for h,interval,r,mark in events[1:]:
        if interval not in (1,2,4,8) or h-prev!=interval or not mark or mark<=0:
            return np.nan
        total += 100*r*mark/price
        prev = h
    return total


def audit():
    for line in (ROOT/'risk/files.sha256').read_text().splitlines()[:16]:
        digest,file = line.split()
        if hashlib.sha256((ROOT/file).read_bytes()).hexdigest()!=digest:
            raise ValueError(file)
    raw = pd.concat([pd.read_csv(ROOT/f'days{i}.csv',header=None) for i in range(8)])
    missing = raw[raw[1]=='missing'].groupby(0)[2].agg(lambda s:min(p[-11:-4] for p in s))
    px = raw[raw[1]<'2026-12-01'].copy()
    px[1] = pd.to_datetime(px[1])
    opens = px.set_index([0,1],verify_integrity=True)[2].astype(float)
    btc = opens.loc['BTCUSDT']
    rates = {}
    for i in range(8):
        with (ROOT/f'extra{i}.jsonl').open() as f:
            for c,d,_,_,_,rs in map(json.loads,f):
                rates[c,pd.Timestamp(d)] = rs
    rows = []
    for c,start in px.groupby(0)[1].min().items():
        d = start+7*DAY
        if c[:-4] in EXCLUDED or missing.get(c,'9999')<str(start)[:7]:
            continue
        if d<pd.Timestamp('2021-12-01') or d+5*DAY>=pd.Timestamp('2026-12-01'):
            continue
        if abs(btc[d-DAY]/btc[d-31*DAY]-1)>.05:
            continue
        prices = opens.loc[c].reindex(pd.date_range(start,periods=13))
        first,last = prices.iloc[7],prices.iloc[-1]
        paid = settlement(rates[c,d],first) if prices.notna().all() else np.nan
        fee = .1*(1+last/first)
        rows.append((c,d,100*(1-last/first)+paid-fee,fee,paid))
    data = pd.DataFrame(rows,columns=['coin','day','net','fees','funding'])
    ref = pd.read_csv(ROOT/'events2329.csv',parse_dates=['day']).query("age==7 and phase=='flat'")
    merged = data.merge(ref,on=['coin','day'],how='outer',validate='1:1',indicator=True)
    if not (merged._merge=='both').all():
        raise ValueError(merged[merged._merge!='both'].coin.tolist())
    np.testing.assert_allclose(merged.net,merged.short,atol=5.1e-7,rtol=0)
    x = data.dropna().copy()
    x['week'] = x.day-pd.to_timedelta(x.day.dt.weekday,unit='D')
    out = []
    for name,g in [('full',x),('early',x[x.day+5*DAY<pd.Timestamp('2024-01-01')]),
                   ('late',x[x.day>=pd.Timestamp('2024-01-01')])]:
        w = g.groupby('week').net.sum()
        stress = (g.net-g.fees).groupby(g.week).sum()
        out.append(dict(sample=name,n=len(g),weeks=len(w),wins=(g.net>0).sum(),net=w.sum(),
                        funding=g.funding.sum(),fees=g.fees.sum(),worst=g.net.min(),
                        ex5=w.sum()-w.nlargest(5).clip(lower=0).sum(),double=stress.sum(),
                        double_ex5=stress.sum()-stress.nlargest(5).clip(lower=0).sum()))
    print(len(data),len(x))
    pd.DataFrame(out).to_csv('day7.csv',index=False,float_format='%.6f')


if __name__=='__main__':
    audit()
