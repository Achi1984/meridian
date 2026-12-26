"""Public historical USD-M 15m candles. No live endpoints."""
import concurrent.futures as cf
import datetime as dt
import hashlib, subprocess, sys, zipfile
from pathlib import Path
from zoneinfo import ZoneInfo
def guard():
    if dt.datetime.now(ZoneInfo("Europe/Vienna")).year >= 2027:
        raise ValueError('locked')
def fetch(job):
    symbol,day,folder=job
    guard()
    name=f'{symbol}USDT-15m-{day}.zip'
    path=folder/name
    if path.exists(): return
    freq='daily' if len(day)>7 else 'monthly'
    url=f'https://data.binance.vision/data/futures/um/{freq}/klines/{symbol}USDT/15m/{name}'
    p=subprocess.run(['curl','-fsSL','--max-time','20',url],capture_output=True)
    if p.returncode or not p.stdout.startswith(b'PK'):
        print('missing',name,flush=True)
        return
    path.write_bytes(p.stdout)
if __name__=='__main__':
    guard()
    folder=Path(sys.argv[2])
    folder.mkdir(exist_ok=True)
    with zipfile.ZipFile(sys.argv[1]) as z:
        names=['BTC']+[Path(n).stem for n in z.namelist() if Path(n).stem.isupper()]
    names=['1000'+n if n in ('PEPE','SHIB') else n for n in names]
    days=['2026-10','2026-11']+[f'2026-12-{i:02}' for i in range(1,21)]
    with cf.ThreadPoolExecutor(12) as pool:
        list(pool.map(fetch,[(s,d,folder) for s in names for d in days]))
