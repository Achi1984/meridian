"""Binance Vision spot day candles. Public historical data only."""
import concurrent.futures, zipfile, subprocess, csv, io, math
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

PANELS = {'original':'ETH SOL XRP ADA BNB'.split(),'transfer':'LTC LINK DOT ATOM BCH'.split()}
COINS = ['BTC']+sum(PANELS.values(),[])
START = date(2021,12,1)
DAYS = [START+timedelta(days=i) for i in range((date(2027,1,1)-START).days)]


def fetch(job):
    k,period = job
    symbol = k+'USDT'
    name = f'{symbol}-1d-{period}'
    path = Path('bars',name+'.zip')
    if not path.exists():
        freq = 'daily' if len(period)>7 else 'monthly'
        url = f'https://data.binance.vision/data/spot/{freq}/klines/{symbol}/1d/{name}.zip'
        raw = subprocess.check_output(['curl','-fsSL','--max-time','25','--retry','1',url])
        path.write_bytes(raw)
    with zipfile.ZipFile(path) as z:
        rows = csv.reader(io.StringIO(z.read(name+'.csv').decode()))
        result = []
        for r in rows:
            if not r[0].isdigit():
                continue
            t = int(r[0])
            dt = datetime.fromtimestamp(t/(1e6 if t>=10**15 else 1e3),timezone.utc)
            o,h,l,c,v,b = [float(r[j]) for j in (1,2,3,4,7,10)]
            if not (str(dt.date()).startswith(period) and dt.time()==datetime.min.time()
                    and 0<l<=min(o,c)<=max(o,c)<=h<math.inf and 0<=b<=v<math.inf and v>0):
                raise ValueError((k,dt))
            result.append((dt.date(),o,h,l,c,v,b))
        return result


def checked(job):
    try:
        return fetch(job)
    except Exception as exc:
        print(job,str(exc)[:100],flush=True)
        return []


def collect():
    Path('bars').mkdir(exist_ok=True)
    months = sorted({str(d)[:7] for d in DAYS if d<date(2026,12,1)})
    jobs = [(k,m) for m in months for k in COINS]
    out = {k:{} for k in COINS}
    with concurrent.futures.ThreadPoolExecutor(12) as pool:
        for (k,m),rows in zip(jobs,pool.map(checked,jobs)):
            for day,*values in rows:
                if day in out[k]:
                    raise ValueError('duplicate')
                out[k][day] = values
        gaps = [(k,str(day)) for day in DAYS for k in COINS if day not in out[k]]
        print('daily fallback',len(gaps),flush=True)
        for (k,day),rows in zip(gaps,pool.map(checked,gaps)):
            for dt,*values in rows:
                out[k][dt] = values
    return {k:[panel[day] for day in DAYS] for k,panel in out.items()}


if __name__=='__main__':
    print({k:len(v) for k,v in collect().items()})
