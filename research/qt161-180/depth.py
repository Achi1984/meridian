"""QT166–170. Public aggregate depth preceding scheduled ALGO 120 legs."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path
import subprocess
import numpy as np
import pandas as pd

ROOT='https://data.binance.vision/data/futures/um/daily'
CACHE=Path('depth_data')
PINS=Path('depth_sources.csv')
INPUT=Path('../btc11-20/algo.csv')

def legs():
    if sha256(INPUT.read_bytes()).hexdigest()!='75b4582c39fa7d010a7fe186556486021c9154ed3f90c96dc34ddda3f01e6ee0':
        raise ValueError('revised ledger')
    d=pd.read_csv(INPUT,parse_dates=['time'])
    time=d.loc[d.state==1,'time'].reset_index(drop=True)
    if len(time)!=62 or not time.is_monotonic_increasing or not time.is_unique:
        raise ValueError('signals')
    return pd.concat([pd.DataFrame({'signal':time,'side':side,'scheduled':time+pd.Timedelta(minutes=delay)})
                      for side,delay in [('buy',1),('sell',121)]],ignore_index=True)


def source(day,kind):
    return f'{ROOT}/{kind}/ALGOUSDT/ALGOUSDT-{kind}-{day}.zip'


def fetch(path,url,optional=False):
    if path.exists():
        return '200'
    tmp=path.with_suffix(path.suffix+'.tmp')
    result=subprocess.run(['curl','-sSL','--max-time','45','--retry','2','-o',str(tmp),
                           '-w','%{http_code}',url],check=True,capture_output=True,text=True)
    if result.stdout=='200':
        tmp.replace(path)
    elif optional and result.stdout=='404':
        tmp.unlink(missing_ok=True)
    else:
        raise ValueError((url,result.stdout))
    return result.stdout


def archive(day):
    path=CACHE/(day+'.zip')
    url=source(day,'bookDepth')
    fetch(path,url)
    check=CACHE/(day+'.CHECKSUM')
    fetch(check,url+'.CHECKSUM')
    h=sha256(path.read_bytes()).hexdigest()
    if h!=check.read_text().split()[0]:
        raise ValueError('checksum '+day)
    return dict(day=day,sha256=h)


def ticker(day):
    url=source(day,'bookTicker')
    res=subprocess.run(['curl','-sSI','-L','--max-time','30','--retry','1','-o','/dev/null',
                        '-w','%{http_code}',url],check=True,capture_output=True,text=True)
    return dict(day=day,bookTicker_http=res.stdout)


def load_day(day):
    raw=pd.read_csv(CACHE/(day+'.zip'),parse_dates=['timestamp'])
    raw=raw.loc[raw.percentage.isin([-1,1])]
    if not raw.timestamp.dt.strftime('%Y-%m-%d').eq(day).all():
        raise ValueError('timestamp day mismatch '+day)
    depth=raw.pivot(index='timestamp',columns='percentage',values='notional')
    depth=depth.rename(columns={-1:'minus_1',1:'plus_1'}).sort_index()
    qty=raw.pivot(index='timestamp',columns='percentage',values='depth')
    depth['minus_avg']=depth.minus_1/qty[-1]
    depth['plus_avg']=depth.plus_1/qty[1]
    return depth


def match(table,at,side):
    if side not in ('buy','sell') or not table.index.is_monotonic_increasing or not table.index.is_unique:
        raise ValueError('side or index')
    i=table.index.searchsorted(at,side='left')-1
    if i<0:
        return {}
    snap=table.index[i]
    x=table.iloc[i]
    if not np.isfinite(x).all() or x.min()<0:
        return {}
    notional=x.plus_1 if side=='buy' else x.minus_1
    return dict(inverted=bool(x.minus_avg>=x.plus_avg),minus_avg=x.minus_avg,plus_avg=x.plus_avg,
                snapshot=snap,age_s=(at-snap).total_seconds(),minus_1=x.minus_1,
                plus_1=x.plus_1,side_notional=notional,at_least_1000=notional>=1000)


def study(t,available):
    out=[]
    for day,rows in t.groupby(t.scheduled.dt.strftime('%Y-%m-%d')):
        table=load_day(day) if day in available else None
        for row in rows.itertuples(index=False):
            for delay in (0,1):
                at=row.scheduled-pd.Timedelta(minutes=1-delay)
                out.append(dict(signal=row.signal,side=row.side,delay_min=delay,at=at,
                                **(match(table,at,row.side) if table is not None else {})))
    return pd.DataFrame(out).sort_values(['delay_min','at','side'])


def main():
    CACHE.mkdir(exist_ok=True)
    t=legs()
    days=sorted(set(t.scheduled.dt.strftime('%Y-%m-%d')))
    source_data=pd.read_csv(PINS,dtype=str)
    if source_data.day.tolist()!=days:
        raise ValueError('source dates')
    available=source_data.dropna(subset=['sha256'])
    with ThreadPoolExecutor(10) as ex:
        for record,pin in zip(ex.map(archive,available.day),available.itertuples()):
            if record['sha256']!=pin.sha256:
                raise ValueError(pin.day+' archive revised')
    result=study(t,set(available.day))
    result.to_csv('depth.csv',index=False,float_format='%.10g')
    result['at_least_1000']=result.at_least_1000.astype('boolean')
    print(result.groupby(['delay_min','side']).agg(observed=('age_s','count'),
        median_age=('age_s','median'),max_age=('age_s','max'),
        minimum=('side_notional','min'),at_least_1000=('at_least_1000','sum')).to_string())


if __name__=='__main__':
    main()
