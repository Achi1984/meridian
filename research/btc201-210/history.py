from inputs210 import collect,keys,Path,sys
import io,zipfile
import pandas as pd
sys.path.insert(0,str(Path('../btc181-190').resolve()))
from transfer import year

def normalize(files):
    for name,p in list(files.items()):
        if not p:
            raise ValueError('missing archive '+name)
        if 'fundingRate' in name:
            continue
        with zipfile.ZipFile(p) as z:
            fn,=z.namelist()
            with z.open(fn) as raw:
                if raw.read(1).isdigit():
                    header=b'open_time,open,high,low,close,volume,close_time,quote_volume,count,taker_buy_volume,taker_buy_quote_volume,ignore\n'
                    files[name]=io.BytesIO(header+z.read(fn))
    return files

def run():
    files=normalize(collect(keys()))
    frames=[]
    for y in [2022,2023]:
        for f in files.values():
            if hasattr(f,'seek'):
                f.seek(0)
        frames.extend(year(files,y,'ALGO'))
    d=pd.DataFrame(frames)
    out=[]
    for (y,k),a in d.groupby([d.start.dt.year,'cost']):
        z=a[a.state==1]
        for mode,g in [('up',z),('high',z[z.vol_ratio>=5]),('other',z[z.vol_ratio<5])]:
            daily=g.groupby(g.start.dt.date).taker.sum()
            out.append(dict(year=y,cost=k,group=mode,n=len(g),fills=g.limit.count(),
              direct=g.taker.sum(),maker=g.maker.sum(),ex_day=daily.sum()-daily.max(),
              ex3=g.taker.sum()-g.taker.clip(lower=0).nlargest(3).sum()))
    d.to_csv('ledger.csv',index=False,float_format='%.12g')
    pd.DataFrame(out).to_csv('years.csv',index=False,float_format='%.10g')

if __name__=='__main__':
    run()
