"""Run with python audit.py variants.csv daily.csv.gz. Outputs in current directory."""
import hashlib
import sys
from pathlib import Path
import numpy as np
import pandas as pd


def read(path, digest):
    if hashlib.sha256(Path(path).read_bytes()).hexdigest() != digest:
        raise ValueError(f"Unexpected snapshot {path}")
    return pd.read_csv(path)


def inventory(raw):
    keys = ['verdict', 'closed', 'net_closed', 'unit', 'ex_top3', 'usable']
    if raw.groupby('strategy_id')[keys].nunique(dropna=False).max().max() > 1:
        raise ValueError('conflicting duplicate')
    d = raw.drop_duplicates('strategy_id').copy()
    stop = d.verdict.eq('STOPPEN')
    d['review'] = np.select([
        d.verdict.eq('GESCHÜTZT'), stop & d.net_closed.lt(0), stop,
        ~d.usable | d.net_closed.isna(), d.closed.fillna(0).eq(0),
        d.net_closed.le(0), d.ex_top3.isna(), d.ex_top3.le(0)],
        ['geschützt','Forschungsarchiv','Kontrolle zurückgestellt','Beleg prüfen',
         'ohne Abschluss','nicht positiv','Top 3 offen','konzentriert'],
        default='positiver Rest')
    return d[['strategy_id','review',*keys,'profit_factor','max_dd_pct','costs','data_utc','note']]


def simulate(prices, lag, fee, timing):
    if not prices.index.is_monotonic_increasing or prices.index.has_duplicates or not (prices > 0).all():
        raise ValueError('invalid series')
    months = prices.groupby(prices.index.to_period('M')).tail(1)
    start = months.index[9]
    avg = months.rolling(10).mean()
    target = (months > avg).astype(float) if timing else months * 0 + 1
    held = target.loc[start:].reindex(prices.loc[start:].index).ffill().shift(lag,fill_value=0)
    held.iloc[-1] = 0
    switches = held.diff().abs().fillna(0)
    gross = 1 + prices.loc[start:].pct_change().fillna(0) * held.shift(fill_value=0)
    nav = 1000 * (gross * (1-fee*switches)).cumprod()
    years = (nav.index[-1]-start).days/365.2425
    return dict(start=str(start.date()),end=str(nav.index[-1].date()),
                usd=nav.iloc[-1],cagr=100*((nav.iloc[-1]/1000)**(1/years)-1),
                dd=100*(1-nav/nav.cummax()).max(),changes=int(switches.sum()))


def compare(data):
    rows = []
    for (era,cost,lag), part in data.groupby(['era','cost','lag']):
        part = part.set_index('date')
        for model in ['RE81','RE134','SMA10']:
            values = part['RE81' if model=='SMA10' else model]
            metrics = simulate(values,lag,dict(base=.001,stress=.0025)[cost],model=='SMA10')
            rows.append(dict(era=era,cost=cost,lag=lag,model=model,**metrics))
    return pd.DataFrame(rows)


if __name__ == '__main__':
    d = inventory(read(sys.argv[1],'518672a6e706be6861432a1c869ba070062f901fa246b1c6acbb3e5332d6720d'))
    d.to_csv('inventory.csv',index=False)
    print(d.review.value_counts())
    raw = read(sys.argv[2],'2477a3cfa5f58cb9128e526746448cf2d659a8573cf24ec72157a0d06020b028')
    raw.date = pd.to_datetime(raw.date)
    results = compare(raw)
    results.to_csv('comparison.csv',index=False,float_format='%.6f')
    print(results.round(2).to_string(index=False))
