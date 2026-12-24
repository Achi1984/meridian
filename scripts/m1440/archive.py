"""Static list per #2426, read-only public monthly archives."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.request import urlopen
import hashlib, time, zipfile

COINS='BNB BCH DOT ATOM UNI FIL'.split()
MONTHS=[f'{y}-{m:02}' for y in [2022,2023,2024] for m in range(1,13)]


def fetch(job):
    coin,month,kind=job
    if month not in MONTHS and month not in [f'{y}-{m:02}' for y in (2025,2026) for m in range(1,13) if (y,m)<(2026,12)]:
        raise ValueError('scope')
    symbol=coin+'USDT'
    prefix='klines/'+symbol+'/15m/' if kind=='15m' else 'fundingRate/'+symbol+'/'
    path=Path('raw')/f'{symbol}-{kind}-{month}.zip'
    for i in range(3):
        try:
            with urlopen('https://data.binance.vision/data/futures/um/monthly/'+prefix+path.name,timeout=15) as f:
                data=f.read(4000000)
            path.write_bytes(data)
            with zipfile.ZipFile(path) as z:
                if z.testzip():
                    raise ValueError('crc')
            return hashlib.sha256(data).hexdigest()+'  '+path.name
        except Exception as exc:
            path.unlink(missing_ok=True)
            reason=str(exc)
            time.sleep(i+1)
    return 'ERROR '+path.name+' '+reason


if __name__=='__main__':
    Path('raw').mkdir(exist_ok=True)
    jobs=[(c,m,k) for c in COINS+['BTC'] for m in MONTHS for k in ['15m','fundingRate'] if c!='BTC' or k=='15m']
    with ThreadPoolExecutor(8) as pool:
        Path('raw/manifest').write_text('\n'.join(pool.map(fetch,jobs))+'\n')
