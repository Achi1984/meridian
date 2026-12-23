"""Use unfilled UTC quote minutes. Quote price scale cancels in bp."""
from prices import HERE, stamp, ThreadPoolExecutor, csv, io, json, time, urllib, Path
from datetime import datetime
import numpy as np
import pyarrow.parquet as pq

ROOT='https://huggingface.co/datasets/Henrik404/dukascopy-ticks/resolve/5b39dfc0a8f0eb7196bf092807aba9a15912d54a/data/'
CAL=list(csv.DictReader((HERE/'calendar.csv').open()))


def quotes(args):
    symbol,month=args
    url=ROOT+symbol+'/'+symbol+'_'+month+'.parquet'
    for attempt in range(3):
        try:
            with urllib.request.urlopen(url,timeout=45) as f:
                table=pq.read_table(io.BytesIO(f.read()),columns=['timestamp','ask','bid'],use_threads=False)
            break
        except Exception as e:
            print(symbol,month,str(e)[:70],flush=True)
            if attempt==2:
                return []
            time.sleep(2**attempt)
    ts=table['timestamp'].to_numpy().astype('datetime64[m]').astype('int64')*60
    bid=table['bid'].to_numpy().astype(float)
    ask=table['ask'].to_numpy().astype(float)
    if np.any(np.diff(ts)<0):
        raise ValueError(month)
    mid=(bid+ask)/2
    if symbol=='EURUSD':
        mid=1e5/mid
    else:
        mid=mid/1000
    out=[]
    for r in CAL:
        if r['day'][:7]!=month:
            continue
        t=stamp(r)
        bounds=np.searchsorted(ts,np.arange(t-60,t+303*60,60))
        bars=[[float(mid[a]),float(mid[b-1])] if b>a and mid[a]>0 and mid[b-1]>0 else None
              for a,b in zip(bounds,bounds[1:])]
        out.append(dict(**r,market='USD' if symbol=='EURUSD' else 'XAU',bars=bars))
    return out


def indices():
    markets={'NQ':{},'ES':{}}
    wanted={stamp(r)+i*60 for r in CAL for i in range(-1,302)}
    for path in sorted(Path('.').glob('??_1min_*.csv')):
        prices=markets[path.name[:2]]
        for r in csv.DictReader(path.open()):
            t=datetime.fromisoformat(r['datetime'])
            if not t.tzinfo:
                raise ValueError(t)
            k=t.timestamp()
            if k in wanted and r['volume'] and float(r['volume'])>0:
                if k in prices:
                    raise ValueError('duplicate')
                prices[k]=[float(r['open']),float(r['close'])]
    return [dict(**r,market=m,bars=[series.get(stamp(r)+60*i) for i in range(-1,302)])
            for r in CAL for m,series in markets.items()]


if __name__=='__main__':
    Path('index.json').write_text(json.dumps(indices()))
    months=sorted({r['day'][:7] for r in CAL})
    jobs=[(s,m) for s in ('EURUSD','XAUUSD') for m in months
          if m<=('2026-04' if s=='EURUSD' else '2026-03')]
    with ThreadPoolExecutor(max_workers=3) as pool:
        events=[e for group in pool.map(quotes,jobs) for e in group]
    Path('fx.json').write_text(json.dumps(events,allow_nan=False))
