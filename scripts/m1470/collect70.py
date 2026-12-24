"""Public Binance USD-M daily metrics. Two strictly prior OI observations."""
from datetime import datetime,timezone
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
import csv,io,zipfile,time,urllib.request


@lru_cache(None)
def read(c,d):
    if not '2023-01-01'<=d<='2026-11-30' or not c.isalpha():
        raise ValueError('scope')
    url=f'https://data.binance.vision/data/futures/um/daily/metrics/{c}USDT/{c}USDT-metrics-{d}.zip'
    for i in range(3):
        try:
            with urllib.request.urlopen(url,timeout=12) as res:
                z=zipfile.ZipFile(io.BytesIO(res.read()))
            lines=z.read(z.namelist()[0]).decode('utf-8-sig').splitlines()
            return {r['create_time']:r['sum_open_interest'] for r in csv.DictReader(lines)}
        except Exception as exc:
            if getattr(exc,'code',0)==404:
                break
            time.sleep(i+1)
    return {}


def gather(row):
    c,t=row
    result=[c,t]
    for lag in (3900,300):
        stamp=datetime.fromtimestamp(int(t)-lag,timezone.utc).strftime('%Y-%m-%d %H:%M:%S')
        result.append(read(c,stamp[:10]).get(stamp,''))
    return result


if __name__=='__main__':
    with open('targets.csv') as f,open('oi.csv','w') as out,ThreadPoolExecutor(8) as pool:
        csv.writer(out).writerows(pool.map(gather,csv.reader(f)))
