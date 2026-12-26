"""RE30–35. Python 3.11+, pandas 2.2, numpy. Offline unless --download."""
import hashlib
import io
import sys
import urllib.request
from pathlib import Path
import numpy as np
import pandas as pd

START, END = pd.Timestamp('2021-11-01'), pd.Timestamp('2026-12-01')
ERAS = [('2022-23','2022-01-29','2024-01-01'),('2024-26','2024-01-29','2026-12-01')]
MODELS = ['HA','EMA','DCA','Hold']


def load(symbol, manifest):
    if symbol not in ('BTC','ETH'):
        raise ValueError('scope')
    parts = []
    for day in pd.date_range(START,END,freq='MS',inclusive='left'):
        if not START <= day < END or day >= pd.Timestamp('2026-12-01'):
            raise ValueError('date')
        pair = symbol+'USDT'
        name = f'{pair}-15m-{day:%Y-%m}.zip'
        url = f'https://data.binance.vision/data/spot/monthly/klines/{pair}/15m/{name}'
        folder = Path('cache')
        if '--download' in sys.argv:
            folder.mkdir(exist_ok=True)
            for ext in ('.CHECKSUM',''):
                file = folder/('spot-'+name+ext)
                if not file.exists():
                    with urllib.request.urlopen(url+ext,timeout=45) as res:
                        file.write_bytes(res.read())
        file = next(p for d in [folder,Path('/tmp/m19205'),Path('/tmp/m193/cache')]
                    if (p:=d/('spot-'+name)).is_file())
        raw = file.read_bytes()
        digest = hashlib.sha256(raw).hexdigest()
        if digest != Path(str(file)+'.CHECKSUM').read_text().split()[0]:
            raise ValueError(name)
        manifest.append((name,digest))
        df = pd.read_csv(io.BytesIO(raw),compression='zip',header=None,
                         usecols=range(6),names=['t','o','h','l','c','v'])
        df.index = pd.to_datetime(df.pop('t'),unit='us' if day.year>=2025 else 'ms')
        grid = pd.date_range(day,day+pd.offsets.MonthBegin(),freq='15min',inclusive='left')
        if day == pd.Timestamp('2023-03-01'):
            grid = grid.difference(pd.date_range('2023-03-24 12:45', periods=5,freq='15min'))
        if not df.index.equals(grid):
            raise ValueError('incomplete '+name)
        if not np.isfinite(df.values).all() or (df.l<=0).any() or (df.v<0).any() or (
            (df.h<df[['o','c']].max(axis=1)) | (df.l>df[['o','c']].min(axis=1))).any():
            raise ValueError('invalid bars')
        parts.append(df)
    return pd.concat(parts)


def signals(bars):
    hc = bars[['o','h','l','c']].mean(axis=1)
    ho = hc.shift().copy()
    ho.iloc[0] = (bars.o.iloc[0]+bars.c.iloc[0])/2
    ho = ho.ewm(alpha=.5,adjust=False).mean()
    fast,slow = [bars.c.ewm(span=n,adjust=False).mean() for n in (20,50)]
    up = (fast>slow)&(fast.shift()<=slow.shift())
    return pd.DataFrame({'EMA':up,'HA':up&(hc>fast)&(hc>ho),'exit':fast<=slow})


def account(data,sig,model,bp,delay):
    fee = bp/10000
    events = {}
    if model in ('EMA','HA'):
        for t,enter,leave in sig[[model,'exit']].itertuples():
            fill = t+pd.Timedelta(minutes=delay)
            if data.index[0]<=fill<data.index[-1] and fill in data.index and (enter or leave):
                events[fill] = enter
    elif model=='DCA':
        events = {t+pd.Timedelta(minutes=delay):True for t in
                  pd.date_range(data.index[0],data.index[-1],freq='MS')[:12]}
    else:
        events[data.index[0]+pd.Timedelta(minutes=delay)] = True
    cash,qty,basis = 1000.,0.,0.
    changes = np.zeros((len(data),2))
    changes[0,0] = cash
    ledger = []
    for t,buy in sorted(events.items())+[(data.index[-1],False)]:
        last = t==data.index[-1]
        price = data.at[t,'c' if last else 'o']
        if buy and (not qty or model=='DCA'):
            if not qty:
                entry = t
            paid = min(cash,1000/12) if model=='DCA' else cash
            cash -= paid
            basis += paid
            qty += paid/(price*(1+fee))
        elif not buy and qty:
            value = qty*price*(1-fee)
            cash += value
            ledger.append((entry,t+pd.Timedelta(minutes=15) if last else t,value-basis))
            qty = basis = 0.
        else:
            continue
        i = data.index.get_loc(t)
        changes[i] = (cash,qty)
    # Cash or inventory is always positive at an event.
    idx = np.maximum.accumulate(np.where(changes.any(axis=1),np.arange(len(data)),0))
    equity = changes[idx,0]+changes[idx,1]*data.c.to_numpy()
    return equity,ledger


def stress(ledger):
    weeks = {}
    profits = []
    for _,end,p in ledger:
        w = end.strftime('%G-W%V')
        weeks[w] = weeks.get(w,0)+p
        profits.append(p)
    def drop(items):
        return sum(profits)-sum(sorted([p for p in items if p>0],reverse=True)[:5])
    return drop(profits),drop(weeks.values())


def run():
    manifest,records,journal = [],[],[]
    market = {}
    for symbol in ['BTC','ETH']:
        prices = load(symbol,manifest)
        bars = prices.resample('4h',label='right').agg({'o':'first','h':'max','l':'min','c':'last'})
        market[symbol] = (prices,signals(bars))
    pd.DataFrame(manifest,columns=['archive','sha256']).to_csv('manifest.csv',index=False)
    for era,start,end in ERAS:
        for model in MODELS:
            for bp,delay in [(7,15),(14,15),(14,60)]:
                cases = {}
                for coin,(prices,sig) in market.items():
                    data = prices.loc[(prices.index>=start)&(prices.index<end)]
                    eq,trades = account(data,sig,model,bp,delay)
                    cases[coin] = eq,trades
                    journal.extend((era,model,bp,delay,coin,*trade) for trade in trades)
                cases['Mix'] = ((cases['BTC'][0]+cases['ETH'][0])/2,
                                [(a,b,p/2) for _,ts in cases.values() for a,b,p in ts])
                for coin,(eq,trades) in cases.items():
                    assert abs(sum(t[2] for t in trades)-eq[-1]+1000)<1e-6
                    dd = max(1-eq/np.maximum.accumulate(np.maximum(eq,1000)))
                    records.append((era,model,coin,bp,delay,len(trades),eq[-1]-1000,dd*100,*stress(trades)))
    df = pd.DataFrame(records,columns='era model coin bp delay n net dd_pct no5 no5weeks'.split())
    df.to_csv('scores.csv',index=False,float_format='%.6f')
    pd.DataFrame(journal,columns='era model bp delay coin entry exit pnl'.split()).to_csv('trades.csv',index=False)
    base = df[df.model=='Hold'].set_index(['era','coin','bp','delay']).net
    rank = []
    for (model,coin),g in df.groupby(['model','coin']):
        primary = g[(g.bp==14)&(g.delay==15)]
        excess = g.set_index(['era','coin','bp','delay']).net-base
        rank.append((model,coin,primary.net.min()/10,primary.dd_pct.max(),g.n.min(),
                     g.no5.min(),g.no5weeks.min(),excess.min(),
                     model not in ('Hold','EMA') and g.n.min()>=30 and
                     g[['net','no5','no5weeks']].min().min()>0 and excess.min()>=0))
    table = pd.DataFrame(rank,columns='model coin worst_pct max_dd_pct min_n min_no5 min_no5weeks min_excess screen'.split())
    table.sort_values(['worst_pct','max_dd_pct'],ascending=[False,True]).to_csv('rank.csv',index=False,float_format='%.4f')


if __name__=='__main__':
    run()
