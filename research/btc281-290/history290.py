import sys
from pathlib import Path
sys.path.insert(0,str(Path('../btc271-280').resolve()))
from frozen280 import series,scan,pd,collect
from sources import fetch,ThreadPoolExecutor

coins=['XRP','XLM','LINK','ADA']
years=range(2022,2026)
days=[f'{y}-{m:02}' for y in range(2021,2026) for m in range(1,13)]
def keys(s,y):
    for d in [f'{y-1}-12']+[f'{y}-{m:02}' for m in range(1,12)]:
        yield f'monthly/klines/{s}USDT/1m/{s}USDT-1m-{d}.zip'
        yield f'monthly/klines/BTCUSDT/15m/BTCUSDT-15m-{d}.zip'
        if not d.endswith('-12'):
            yield f'monthly/fundingRate/{s}USDT/{s}USDT-fundingRate-{d}.zip'

def run(ref=None):
    base=[f'monthly/klines/BTCUSDT/1d/BTCUSDT-1d-{m}.zip' for m in days]
    todo=base+list(dict.fromkeys(k for s in coins for y in years for k in keys(s,y)))
    with ThreadPoolExecutor(18) as pool:
        items=dict(zip(todo,pool.map(fetch,todo)))
    if not all(items.values()):
        raise ValueError('missing archive')
    from gaps import repair,gaps,daily
    import tempfile
    missing={Path(k).name:dates for k,v in items.items() if '/1m/' in k and (dates:=gaps(v[0]))}
    print(missing,flush=True)
    extra=[daily(name,day) for name,dates in missing.items() for day in dates]
    files=collect(todo+extra)
    o=series(files,'BTC','1d',days).o
    rows=[]
    with tempfile.TemporaryDirectory() as tmp:
        repair(files,missing,Path(tmp))
        for s in coins:
            for y in years:
                rows.extend(r for r in scan(files,o,s,y) if r['side']==-1)
                if ref:
                    check(files,s,y,ref)
    a=pd.DataFrame(rows)
    if a.duplicated(['symbol','start']).any():
        raise ValueError('duplicate')
    a.to_csv('short.csv',index=False,float_format='%.15g')
    print(a.groupby(['symbol',a.start.dt.year]).selected.agg(['size','sum']))

def check(files,s,y,ref):
    ms=[f'{y-1}-12']+[f'{y}-{m:02}' for m in range(1,12)]
    a=series(files,s,'1m',ms).resample('15min').agg(dict(o='first',l='min',c='last',v='sum'))
    median=a.v.shift().rolling(96).median()
    raw=((a.l<=.98*a.o.shift(3))&(a.c>a.o)&(a.c>=1.005*a.l)&(a.v/median>=1.5))
    o,l,c,v=[a[k].tolist() for k in ['o','l','c','v']]
    for i in range(96,len(a)):
        if ref(o[i-3],o[i],l[i],c[i],v[i],v[i-96:i])!=raw.iat[i]:
            raise ValueError((s,a.index[i]))

if __name__=='__main__':
    run()
