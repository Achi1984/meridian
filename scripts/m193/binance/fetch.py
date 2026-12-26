"""Public historical Binance Vision candles only. #2615"""
from datetime import datetime
from zoneinfo import ZoneInfo
from pathlib import Path
import concurrent.futures as cf
import subprocess, sys

DATES=[f'{y}-{m:02}' for y in range(2024,2027) for m in range(1,13) if (y,m)<(2026,12)]+[f'2026-12-{d:02}' for d in range(1,21)]
SYMS=['ALGO','ETH','BTC','ENA']
PAIRS=[(s,m) for m in ['perp','spot'] for s in SYMS]
def guard():
    if datetime.now(ZoneInfo('Europe/Vienna')).year>=2027: raise ValueError('locked')
def dates(symbol):
    return DATES[4:] if symbol=='ENA' else DATES
def names(s,market,date):
    prefix='spot' if market=='spot' else 'futures/um'
    freq='daily' if len(date)>7 else 'monthly'
    name=f'{s}USDT-15m-{date}.zip'
    return market+'-'+name, f'https://data.binance.vision/data/{prefix}/{freq}/klines/{s}USDT/15m/{name}'
def get(job):
    root,name,url=job
    guard()
    p=root/'cache'/name
    if p.exists():return True
    r=subprocess.run(['curl','-fsSL','--max-time','30','--retry','2',url],capture_output=True)
    guard()
    if r.returncode or (name.endswith('.zip') and not r.stdout.startswith(b'PK')):
        print(name,r.stderr[:90],flush=True)
        return False
    p.write_bytes(r.stdout)
    return True
if __name__=='__main__':
    guard()
    root=Path(sys.argv[1])
    (root/'cache').mkdir(exist_ok=True,parents=True)
    with cf.ThreadPoolExecutor(12) as pool:
        for ext in ['','.CHECKSUM']:
            jobs=[(root,n+ext,u+ext) for s,m in PAIRS for d in dates(s) for n,u in [names(s,m,d)]]
            ok=list(pool.map(get,jobs))
            print(ext,sum(ok),len(ok),flush=True)
