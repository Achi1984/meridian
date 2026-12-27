from pathlib import Path
import hashlib,subprocess
from concurrent.futures import ThreadPoolExecutor

COINS='BTC ETH ADA DOGE SOL XRP'.split()
MONTHS=[f'{y}-{m:02d}' for y in range(2022,2027) for m in range(1,13) if (y,m)<(2026,12)]
def archive(job):
    coin,month=job
    if coin not in COINS or month not in MONTHS:
        raise ValueError('scope')
    name=f'{coin}USDT-5m-{month}.zip'
    path=Path('cache')/name
    path.parent.mkdir(exist_ok=True)
    url=f'https://data.binance.vision/data/spot/monthly/klines/{coin}USDT/5m/{name}'
    for ext in ('.CHECKSUM',''):
        f=Path(str(path)+ext)
        if not f.exists():
            f.write_bytes(subprocess.check_output(['curl','-fsS','--max-time','35','--retry','2',url+ext]))
    digest=hashlib.sha256(path.read_bytes()).hexdigest()
    if digest!=Path(str(path)+'.CHECKSUM').read_text().split()[0]:
        raise ValueError(name)
    return path,digest

if __name__=='__main__':
    with ThreadPoolExecutor(12) as pool:
        list(pool.map(archive,[(c,m) for c in COINS for m in MONTHS]))
