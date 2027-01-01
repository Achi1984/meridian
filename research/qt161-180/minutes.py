"""Use original monthly Binance USD-M checksums and a second local manifest."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path
import subprocess
import pandas as pd
import numpy as np

def get(url):
    path=Path('minutes')/url.split('/')[-1]
    path.parent.mkdir(exist_ok=True)
    for ext in ('','.CHECKSUM'):
        x=Path(str(path)+ext)
        if not x.exists():
            tmp=Path(str(x)+'.tmp')
            subprocess.run(['curl','-fsSL','--max-time','90','--retry','2',url+ext,'-o',str(tmp)],check=True)
            tmp.rename(x)
    digest=sha256(path.read_bytes()).hexdigest()
    if digest!=Path(str(path)+'.CHECKSUM').read_text().split()[0]:
        raise ValueError(url)
    return path,digest+' '+url

def files():
    base='https://data.binance.vision/data/futures/um/monthly/'
    urls=[base+folder+f'/ALGOUSDT-{key}-2026-{m:02d}.zip'
          for folder,key in [('klines/ALGOUSDT/1m','1m'),('fundingRate/ALGOUSDT','fundingRate')]
          for m in range(1,12)]
    with ThreadPoolExecutor(7) as ex:
        return list(ex.map(get,urls))

def load():
    items=files()
    if [v for _,v in items]!=Path('minute_pins.txt').read_text().splitlines():
        raise ValueError('revised source')
    p=pd.concat(pd.read_csv(f,usecols=['open_time','open']) for f,_ in items[:11])
    p.index=pd.to_datetime(p.open_time,unit='ms')
    if not p.index.equals(pd.date_range('2026-01-01','2026-12-01',freq='min',inclusive='left')) or not np.isfinite(p.open).all() or p.open.min()<=0:
        raise ValueError('minute coverage')
    f=pd.concat(pd.read_csv(x) for x,_ in items[11:])
    raw=pd.to_datetime(f.calc_time,unit='ms')
    f.index=raw.dt.round('h')
    if ((raw-raw.dt.round('h')).abs().max()>pd.Timedelta('1min') or not f.index.is_unique or
        f.index[0]!=p.index[0] or f.index[-1]+pd.Timedelta(hours=int(f.funding_interval_hours.iloc[-1]))<=p.index[-1] or
        not (f.index.to_series().diff().iloc[1:]==pd.to_timedelta(f.funding_interval_hours.iloc[1:],unit='h')).all()
        or not np.isfinite(f.last_funding_rate).all()):
        raise ValueError('funding coverage')
    return p.open,(f.last_funding_rate*p.open.loc[f.index]).reindex(p.index,fill_value=0).cumsum()
