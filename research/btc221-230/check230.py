from pathlib import Path
import sys,hashlib,zipfile
import pandas as pd
sys.path.insert(0,str(Path('../btc171-180').resolve()))
from sources import fetch

def archive(folder,token):
    for line in Path('../'+folder+'/pins.txt').read_text().splitlines():
        digest,key=line.split()
        if token not in key:
            continue
        path=Path('../'+folder+'/cache')/Path(key).name
        if not path.exists():
            path,_=fetch(key)
        if hashlib.sha256(path.read_bytes()).hexdigest()!=digest:
            raise ValueError(key)
        if 'fundingRate' in key:
            yield pd.read_csv(path)
        else:
            with zipfile.ZipFile(path) as z:
                with z.open(z.namelist()[0]) as f:
                    header=None if f.read(1).isdigit() else 0
            x=pd.read_csv(path,usecols=[0,1],header=header)
            x.columns=['ms','open']
            x.index=pd.to_datetime(x.ms,unit='ms')
            yield x.open

def flags(o,t):
    i=o.index.searchsorted(t-pd.Timedelta('1min'))
    if i<201 or t-pd.Timedelta('1min')-o.index[i-1]>pd.Timedelta('1D'):
        raise ValueError('history')
    return tuple(bool(o.iloc[j-1]>o.iloc[j-200:j].mean()) for j in (i,i-1))

def inputs():
    o=pd.concat(archive('btc211-220','BTCUSDT-1d-'))
    p,=archive('btc201-210','ALGOUSDT-1m-2022-11')
    f,=archive('btc201-210','ALGOUSDT-fundingRate-2022-11')
    for s,start,end,freq in [(o,'2021-06-01','2026-12-01','D'),(p,'2022-11-01','2022-12-01','min')]:
        if not s.index.equals(pd.date_range(start,end,freq=freq,inclusive='left')) or not (s>0).all():
            raise ValueError('price calendar')
    f.index=pd.to_datetime(f.calc_time,unit='ms').dt.round('h')
    if not f.index.equals(p.index[::480]):
        raise ValueError('funding calendar')
    return o,p,(f.last_funding_rate*p.loc[f.index])

def run(ref=None):
    o,p,f=inputs()
    a=pd.read_csv('../btc211-220/phase.csv',parse_dates=['start','day'])
    delayed=[]
    for r in a.itertuples():
        pair=flags(o,r.start)
        prior=o[o.index<r.start-pd.Timedelta('1min')]
        if pair[0]!=r.warm or prior.index[-1]!=r.day or (ref and pair!=ref(prior.tolist())):
            raise ValueError(r.start)
        delayed.append(pair[1])
    a['lag']=delayed
    a['changed']=a.lag!=a.warm
    if ref:
        return len(a)
    a[['symbol','start','warm','lag']].to_csv('calendar.csv',index=False)
    a.groupby(['symbol',a.start.dt.year.rename('year')]).agg(
        signals=('day','size'),days=('day','nunique'),above=('warm','sum'),lag=('lag','sum'),
        changed=('changed','sum')).to_csv('coverage.csv')
    d=pd.read_csv('../btc211-220/new.csv',parse_dates=['start'])
    d=d[(d.symbol=='ALGO')&(d.cost==1)&(d.start.dt.strftime('%Y-%m')=='2022-11')].copy()
    if not (p.loc[d.start].to_numpy()==d.opening.to_numpy()).all():
        raise ValueError('price mismatch')
    d['exit_price']=p.loc[d.start+pd.Timedelta('120min')].to_numpy()
    d['paid']=[f[(f.index>t)&(f.index<=t+pd.Timedelta('120min'))].sum() for t in d.start]
    d[['start','opening','limit','exit_price','paid']].to_csv('nov.csv',index=False)
    print(len(a),len(d),a.changed.sum())

if __name__=='__main__':
    run()
