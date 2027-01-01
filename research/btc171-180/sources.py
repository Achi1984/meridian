from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import subprocess,sys

def urls():
    for y in (2024,2025,2026):
        for m in [f'{y-1}-12']+[f'{y}-{i:02}' for i in range(1,12)]:
            for sym,bar in [('ALGOUSDT','1m'),('BTCUSDT','1d')]:
                yield f'monthly/klines/{sym}/{bar}/{sym}-{bar}-{m}.zip'
            if not m.endswith('-12'):
                yield f'monthly/fundingRate/ALGOUSDT/ALGOUSDT-fundingRate-{m}.zip'
        yield f'monthly/klines/BTCUSDT/1d/BTCUSDT-1d-{y-1}-11.zip'

def fetch(key):
    url='https://data.binance.vision/data/futures/um/'+key
    name=key.split('/')[-1]
    path=Path('cache')/name
    path.parent.mkdir(exist_ok=True)
    for folder in ('../qt161-180/minutes','../btc02-10/data','../btc11-20/data'):
        x=Path(folder)/name
        if x.exists() and Path(str(x)+'.CHECKSUM').exists():
            path=x
            break
    for ext in ('','.CHECKSUM'):
        x=Path(str(path)+ext)
        if not x.exists():
            tmp=Path(str(x)+'.part')
            r=subprocess.run(['curl','-fsSL','--retry','1','--max-time','60',url+ext,'-o',str(tmp)],capture_output=True)
            if r.returncode:
                print(name,ext,r.stderr.decode()[:60],flush=True)
                return None
            tmp.replace(x)
    digest=sha256(path.read_bytes()).hexdigest()
    if digest!=Path(str(path)+'.CHECKSUM').read_text().split()[0]:
        raise ValueError(name)
    return path,digest

def collect(keys):
    keys=sorted(set(keys))
    with ThreadPoolExecutor(6) as pool:
        items=dict(zip(keys,pool.map(fetch,keys)))
    out=''.join((v[1] if v else 'missing')+' '+k+'\n' for k,v in items.items())
    pin=Path('pins.txt')
    if pin.exists() and pin.read_text()!=out:
        raise ValueError('archive coverage or digest changed')
    pin.write_text(out)
    return {k.split('/')[-1]:v[0] if v else None for k,v in items.items()}

if __name__=='__main__':
    collect(urls())
