from pathlib import Path
import pandas as pd
import numpy as np
import hashlib,io,subprocess
from concurrent.futures import ThreadPoolExecutor

COINS='BTC ETH ADA DOGE SOL XRP'.split()
MONTHS=pd.date_range('2022-01-01','2026-11-01',freq='MS').strftime('%Y-%m').tolist()
def get(kind,coin,m):
    if coin not in COINS or m not in MONTHS or kind not in ['spot','perp','fund','mark']:
        raise ValueError('scope')
    pair=coin+'USDT'
    name=f"{pair}-{'fundingRate' if kind=='fund' else '15m'}-{m}.zip"
    route={'spot':'spot/monthly/klines','perp':'futures/um/monthly/klines',
           'mark':'futures/um/monthly/markPriceKlines','fund':'futures/um/monthly/fundingRate'}[kind]
    url=f"https://data.binance.vision/data/{route}/{pair}/"+('' if kind=='fund' else '15m/')+name
    dirs={'spot':['m19205','m193/cache','m195transfer/cache'],
          'perp':['m19185','m19210','m195relative/cache','m195transfer/cache','m193/cache','m19190','m19170'],
          'fund':['m19185','m19190','m19210','m195relative/cache','m193/cache'],'mark':[]}
    path=Path('cache')/(kind+'-'+name)
    for folder in dirs[kind]:
        prefix=kind+'-' if kind=='spot' or (kind=='perp' and folder not in ['m19185','m19210']) else ''
        p=Path('/tmp')/folder/(prefix+name)
        if p.exists() and Path(str(p)+'.CHECKSUM').exists():
            path=p
            break
    for ext in ('.CHECKSUM',''):
        f=Path(str(path)+ext)
        if not f.exists():
            f.parent.mkdir(exist_ok=True)
            f.write_bytes(subprocess.check_output(["curl","-fsS","--retry","1","--max-time","25",url+ext]))
    raw=path.read_bytes()
    h=hashlib.sha256(raw).hexdigest()
    if h!=Path(str(path)+'.CHECKSUM').read_text().split()[0]:
        raise ValueError(path)
    return raw,h

def download(job):
    try:
        get(*job)
    except Exception as e:
        print(job,str(e)[:150],flush=True)

if __name__=='__main__':
    with ThreadPoolExecutor(12) as pool:
        list(pool.map(download,[(k,c,m) for k in ['perp','fund','mark'] for c in COINS for m in MONTHS]))

def markday(coin,date,kind="mark"):
    if coin not in COINS or date[:7] not in MONTHS or pd.Timestamp(date).strftime('%Y-%m-%d')!=date:
        raise ValueError('scope')
    name=f'{coin}USDT-15m-{date}.zip'
    route={'perp':'klines','mark':'markPriceKlines'}[kind]
    path=Path('cache')/(kind+'-'+name)
    local=Path('/tmp/m19185')/name
    if kind=='perp' and local.is_file() and Path(str(local)+'.CHECKSUM').is_file():
        path=local
    url=f'https://data.binance.vision/data/futures/um/daily/{route}/{coin}USDT/15m/{name}'
    for ext in ('.CHECKSUM',''):
        f=Path(str(path)+ext)
        if not f.exists():
            f.write_bytes(subprocess.check_output(['curl','-fsS','--retry','1','--max-time','25',url+ext]))
    raw=path.read_bytes()
    h=hashlib.sha256(raw).hexdigest()
    if h!=Path(str(path)+'.CHECKSUM').read_text().split()[0]:
        raise ValueError(path)
    return raw,h
