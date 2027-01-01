from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import subprocess,sys

def fetch(key):
    url='https://data.binance.vision/data/futures/um/'+key
    name=key.split('/')[-1]
    path=Path('cache')/name
    path.parent.mkdir(exist_ok=True)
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

