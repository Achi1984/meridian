"""Historical USD-M start proxy. Only pre-2027 monthly archives."""
from concurrent.futures import ThreadPoolExecutor
from urllib.request import urlopen
from urllib.error import HTTPError
from datetime import datetime,timezone
import io,hashlib,time,csv,zipfile

COINS='ADA ALGO AVAX DOGE ENA ETC ICP LINK LTC SOL WLD XRP ATOM BCH BNB DOT FIL UNI AAVE APT ARB NEAR OP SUI CRV GALA INJ RUNE SAND TRX'.split()


def first(c):
    s=c+'USDT'
    prefix='https://data.binance.vision/data/futures/um/monthly/klines/'+s+'/15m/'
    for y in range(2019,2026):
        for m in range(1,13):
            if (y,m)<(2019,9):
                continue
            name=f'{s}-15m-{y}-{m:02}.zip'
            for attempt in range(3):
                try:
                    with urlopen(prefix+name,timeout=10) as r:
                        raw=r.read(4000000)
                    z=zipfile.ZipFile(io.BytesIO(raw))
                    t=min(int(line.split(b',')[0]) for line in z.read(z.namelist()[0]).splitlines()
                          if line and line[0:1].isdigit())
                    stamp=datetime.fromtimestamp(t/1000,timezone.utc)
                    if (stamp.year,stamp.month)!=(y,m):
                        raise ValueError('month')
                    return c,t//1000,stamp.isoformat(),name,hashlib.sha256(raw).hexdigest()
                except HTTPError as e:
                    if e.code==404:
                        break
                except Exception:
                    pass
                time.sleep(1+attempt)
            else:
                return c,'','','unknown '+name,''
    return c,'','','missing',''


if __name__=='__main__':
    with ThreadPoolExecutor(8) as pool,open('first.csv','w') as f:
        out=csv.writer(f,lineterminator='\n')
        out.writerow(('coin','t','utc','archive','sha256'))
        out.writerows(pool.map(first,COINS))
