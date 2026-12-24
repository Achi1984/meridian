"""M13.87. Offline audit of fixed half-size positions. No inferred fills."""
from contextlib import chdir
from pathlib import Path
from math import isclose, isfinite
import sys
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT / 'ok80'))
from depth80 import quotes, walk


def diagnose(r, asks, bands):
    key = r.coin, r.day, r.minute
    if not ('2021-12-01' <= r.day <= '2026-11-25' and 0 <= r.minute <= 7200):
        raise ValueError(key)
    if r.venue not in ('OKX','Binance') or r.kind not in ('entry','partial','exit'):
        raise ValueError('scope')
    if not all(isfinite(x) and x > 0 for x in (r.price,r.units,r.step)):
        raise ValueError('invalid magnitude')
    paid = r.price*r.units
    seen = pd.notna(r.prior) and isfinite(r.prior) and r.prior >= 0
    out = dict(venue=r.venue, coin=r.coin, day=r.day, minute=r.minute, kind=r.kind,
               notional=paid, prior=r.prior, below5=paid < 5-1e-10,
               turnover=('missing' if not seen else 'over' if paid > .01*r.prior+1e-10 else 'within'))
    if r.kind == 'entry':
        return [dict(**out, source='bid', delay=0, status='missing')]
    if r.venue == 'Binance':
        band = bands.get(key)
        ok = band is not None and 0 < band.age_sec <= 300 and isfinite(band.ask1) and band.ask1 >= 0
        status = 'missing' if not ok else 'exceeds' if paid > band.ask1 else 'in_band'
        return [dict(**out, source='ask1pct', delay=0, status=status,
                     ask1=band.ask1 if ok else None)]
    qty = round(r.units/r.step)
    if qty < 1 or not isclose(qty,r.units/r.step,rel_tol=1e-10):
        raise ValueError('fractional contracts')
    rows = []
    for delay in (0,5000):
        book = asks.get((*key, delay))
        fill = walk(book,qty) if book else None
        status = 'missing' if not book else 'shortage' if fill is None else 'covered'
        row = dict(**out, source='ask20', delay=delay, status=status)
        if fill:
            row.update(vwap=fill[0], levels=fill[1], impact=(fill[0]-book[0][0])*r.units)
        rows.append(row)
    return rows


def run(legs):
    # Legacy quotes() resolves frozen snapshots relative to cwd. Offline serial use only.
    with chdir(ROOT/'ok80'):
        asks = quotes()
    bands = pd.read_csv(ROOT/'ok75/bands.csv')
    keys = ['coin','day','minute']
    if bands.duplicated(keys).any() or legs.duplicated(['venue','kind',*keys]).any():
        raise ValueError('duplicate evidence or leg')
    by_key = {(b.coin,b.day,b.minute):b for b in bands.itertuples()}
    df = pd.DataFrame([x for r in legs.itertuples() for x in diagnose(r,asks,by_key)])
    summary = []
    for (venue,kind,source,delay),f in df.groupby(['venue','kind','source','delay']):
        counts = {s:int((f.status==s).sum()) for s in ('covered','shortage','in_band','exceeds','missing')}
        summary.append(dict(venue=venue,kind=kind,source=source,delay=delay,n=len(f),
                            below5=f.below5.sum(),over1=(f.turnover=='over').sum(),
                            unknown_prior=(f.turnover=='missing').sum(),**counts))
    result = pd.DataFrame(summary)
    result.to_csv(HERE/'liquidity.csv',index=False)
    for i in range(0,len(df),100):
        df.iloc[i:i+100].to_csv(HERE/f'legcheck{i//100}.csv',index=False,float_format='%.12g')
    return result
