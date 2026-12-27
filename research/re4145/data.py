from pathlib import Path
import pandas as pd
import numpy as np
import hashlib,io,sys,urllib.request

COINS='BTC ETH ADA DOGE SOL XRP'.split()
PERIODS=[('early','2022-01-29','2024-01-01'),('late','2024-01-29','2026-12-01')]
def data(coin,start,end,manifest):
    if coin not in COINS or (start,end) not in [p[1:] for p in PERIODS]:
        raise ValueError('scope')
    chunks=[]
    for date in pd.date_range(start[:7]+'-01',end,freq='MS',inclusive='left'):
        name=f'{coin}USDT-15m-{date:%Y-%m}.zip'
        url=f'https://data.binance.vision/data/spot/monthly/klines/{coin}USDT/15m/{name}'
        if '--download' in sys.argv:
            Path('cache').mkdir(exist_ok=True)
            for ext in ('.CHECKSUM',''):
                file=Path('cache')/('spot-'+name+ext)
                if not file.exists():
                    with urllib.request.urlopen(url+ext,timeout=45) as response:
                        file.write_bytes(response.read())
        file=next(p for d in ['cache','/tmp/m19205','/tmp/m193/cache','/tmp/m195transfer/cache']
                  if (p:=Path(d)/('spot-'+name)).is_file())
        raw=file.read_bytes()
        digest=hashlib.sha256(raw).hexdigest()
        if digest!=Path(str(file)+'.CHECKSUM').read_text().split()[0]:
            raise ValueError(name)
        manifest.append((name,digest))
        df=pd.read_csv(io.BytesIO(raw),compression='zip',header=None,usecols=[0,1,4],names=['time','open','close'])
        df.index=pd.to_datetime(df.pop('time'),unit='us' if date.year>=2025 else 'ms')
        grid=pd.date_range(date,date+pd.offsets.MonthBegin(),freq='15min',inclusive='left')
        if not df.index.is_monotonic_increasing or df.index.has_duplicates or not df.index.isin(grid).all() or not np.isfinite(df.values).all() or df.min().min()<=0:
            raise ValueError(name)
        chunks.append(df.reindex(grid))
    return pd.concat(chunks).loc[start:]

if __name__=='__main__':
    for era,start,end in PERIODS:
        for coin in COINS:
            frame=data(coin,start,end,[])
            print(coin,era,len(frame),frame[frame.open.isna()].index[:10])
