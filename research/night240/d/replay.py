"""RE31–40, offline only. See README for the pinned reference and input format."""
import csv
import hashlib
import sys
import io
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo
import pandas as pd
import numpy as np

STARTS = {'2022-23': ('2022-01-29','2024-01-01'), '2024-26': ('2024-01-29','2026-12-01')}
RULES = ('original','half','pause','week','stop','target')
STEP = pd.Timedelta(minutes=15)


def guard():
    if datetime.now(ZoneInfo('Europe/Vienna')).year >= 2027:
        raise RuntimeError('cutoff')


def bars(ref, coin, roots):
    guard()
    manifest = pd.read_csv(ref/'manifest.csv').set_index('archive').sha256
    parts = []
    for m in pd.date_range('2021-11-01','2026-11-01',freq='MS'):
        guard()
        key = f'{coin}USDT-15m-{m:%Y-%m}.zip'
        raw = next((root/('spot-'+key)).read_bytes() for root in roots if (root/('spot-'+key)).exists())
        if hashlib.sha256(raw).hexdigest() != manifest.at[key]:
            raise ValueError(key)
        d = pd.read_csv(io.BytesIO(raw),compression='zip',header=None,usecols=[0,1,2,3,4])
        d.index = pd.to_datetime(d.pop(0),unit='ms' if m.year < 2025 else 'us')
        d.columns = ['open','high','low','close']
        parts.append(d)
    d = pd.concat(parts)
    expect = pd.date_range('2021-11-01','2026-12-01',inclusive='left',freq=STEP)
    gap = pd.date_range('2023-03-24 12:45',periods=5,freq=STEP)
    if not d.index.equals(expect.difference(gap)) or not np.isfinite(d.values).all() or d.min().min()<=0:
        raise ValueError('grid/prices')
    return d


def crosses(d):
    # Build close timestamps directly from first 15-minute open in each 4h bin.
    fast = slow = ha = last = None
    signals = []
    for t,b in d.groupby(d.index.floor('4h')):
        o,c = b.open.iloc[0],b.close.iloc[-1]
        hc = (o+c+b.high.max()+b.low.min())/4
        if fast is None:
            fast = slow = c
            ha = (o+c)/2
        else:
            ha = (ha+last)/2
        prior = fast<=slow
        fast += (c-fast)*2/21
        slow += (c-slow)*2/51
        last = hc
        if prior != (fast<=slow):
            signals.append((t+16*STEP,fast>slow,hc>max(ha,fast)))
    return signals


def earlier(d,a,b,rule,lag):
    if rule=='week' and d.index[b]-d.index[a]>pd.Timedelta(days=7):
        return d.index.get_loc(d.index[a]+pd.Timedelta(days=7))
    if rule in ('stop','target'):
        price = d.open.iloc[a]
        close = d.close.values[a:b]
        hit = np.flatnonzero(close<=price*.9 if rule=='stop' else close>=price*1.2)
        if len(hit):
            when = d.index[a+hit[0]]+STEP+lag
            if when<d.index[b]:
                return d.index.get_loc(when)
    return b


def simulate(d,signals,model,bp,delay,rule):
    lag = pd.Timedelta(minutes=delay)
    last = len(d)-1
    if model=='DCA':
        buys = [d.index.get_loc(t+lag) for t in pd.date_range(d.index[0],d.index[-1],freq='MS')[:12]]
        periods = [(buys,last)]
    elif model=='Hold':
        periods = [([d.index.get_loc(d.index[0]+lag)],last)]
    else:
        periods = []
        start = None
        for t,up,green in signals:
            if not d.index[0]<=t+lag<d.index[-1]:
                continue
            j = d.index.get_loc(t+lag)
            if up and (model=='EMA' or green):
                start = j
            if not up and start is not None:
                periods.append(([start],j))
                start = None
        if start is not None:
            periods.append(([start],last))
    fee = bp/10000
    cash = 1000.
    eq = np.full(len(d),cash)
    trades = []
    changed = 0
    for buys,sell in periods:
        a = buys[0]
        b = earlier(d,a,sell,rule,lag)
        changed += b!=sell
        before = cash
        qty = 0.
        amount = cash*(.5 if rule=='half' else 1)/len(buys)
        for j,k in zip(buys,buys[1:]+[b]):
            qty += amount/d.open.iloc[j]/(1+fee)
            cash -= amount
            eq[j:k] = cash + qty*d.close.values[j:k]
        cash += qty*(d.close.iloc[b] if b==last else d.open.iloc[b])*(1-fee)
        eq[b:] = cash
        end = d.index[b]+(STEP if b==last else pd.Timedelta(0))
        trades.append((d.index[a],end,cash-before))
        if rule=='pause' and cash<before:
            break
    return eq,trades,changed


def metrics(eq,ledger):
    w = {}
    for _,end,x in ledger:
        key = end.isocalendar()[:2]
        w[key] = w.get(key,0)+x
    net = eq[-1]-1000
    def rest(items):
        return net-sum(sorted([x for x in items if x>0])[-5:])
    dd = 100*max(1-eq/np.maximum.accumulate(np.r_[1000,eq])[1:])
    return len(ledger),net,dd,rest(x for _,_,x in ledger),rest(w.values())


def run(ref,roots):
    guard()
    journal = pd.read_csv(ref/'trades.csv',parse_dates=['entry','exit'])
    expected = pd.read_csv(ref/'scores.csv')
    data = {c:bars(ref,c,roots) for c in ('BTC','ETH')}
    signals = {c:crosses(d) for c,d in data.items()}
    rows = []
    checked = 0
    for (era,model,bp,delay),group in expected.groupby(['era','model','bp','delay']):
        start,end = STARTS[era]
        for rule in RULES if model in ('EMA','HA') else ('original',):
            accounts = {}
            for c,d in data.items():
                sample = d[(d.index>=start)&(d.index<end)]
                eq,trades,n = simulate(sample,signals[c],model,bp,delay,rule)
                accounts[c] = eq,trades,n
                if rule=='original':
                    j = journal.query('era==@era and model==@model and bp==@bp and delay==@delay and coin==@c')
                    for (a,b,x),(u,v,y) in zip(trades,j[['entry','exit','pnl']].values,strict=True):
                        if (a,b)!=(u,v) or abs(x-y)>1e-7:
                            raise ValueError((a,b,x,u,v,y))
                        checked += 1
            accounts['Mix'] = (sum(x for x,_,_ in accounts.values())/2,
                [(a,b,x/2) for _,ledger,_ in accounts.values() for a,b,x in ledger],
                sum(n for _,_,n in accounts.values()))
            for c,(eq,ledger,n) in accounts.items():
                result = metrics(eq,ledger)
                if rule=='original':
                    cols = ['n','net','dd_pct','no5','no5weeks']
                    np.testing.assert_allclose(result,group[group.coin==c][cols].values[0],rtol=0,atol=5.1e-7)
                rows.append((era,model,bp,delay,rule,c,n,*result))
    if checked!=len(journal) or checked!=1152 or len(rows)!=252:
        raise ValueError('coverage')
    out = pd.DataFrame(rows,columns='era model bp delay rule coin earlier n net dd_pct no5 no5weeks'.split())
    out.to_csv('re40.csv',index=False,float_format='%.6f')
    print(checked,'trades, 72 baselines, 180 additional scenarios')


if __name__=='__main__':
    run(Path(sys.argv[1]),list(map(Path,sys.argv[2:])))
