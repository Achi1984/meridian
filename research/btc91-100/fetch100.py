"""Public BTCUSDT USD-M event-day archives."""
import csv
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path
import subprocess

def source(d,k):
    return f'https://data.binance.vision/data/futures/um/daily/{k}/BTCUSDT/BTCUSDT-{k}-{d}.zip'

def fetch(url):
    path=Path('data')/url.split('/')[-1]
    path.parent.mkdir(exist_ok=True)
    for ext in ('','.CHECKSUM'):
        p=Path(str(path)+ext)
        if not p.exists():
            tmp=p.with_suffix(p.suffix+'.tmp')
            subprocess.run(['curl','-fsSL','--retry','2','--max-time','35',url+ext,'-o',str(tmp)],check=True)
            tmp.replace(p)
    digest=sha256(path.read_bytes()).hexdigest()
    if digest!=Path(str(path)+'.CHECKSUM').read_text().split()[0]:
        raise ValueError(url)
    return digest+' '+url

def urls():
    with open('../btc81-90/events90.csv') as f:
        dates=[r['date'] for r in csv.DictReader(f)]
    return [source(d,k) for k in ('metrics','bookDepth') for d in dates]

if __name__=='__main__':
    missing={x.split()[1] for x in Path('pins100.txt').read_text().splitlines() if x.startswith('MISSING ')}
    with ThreadPoolExecutor(12) as ex:
        rows=list(ex.map(lambda u:'MISSING '+u if u in missing else fetch(u),urls()))
    if rows!=Path('pins100.txt').read_text().splitlines():
        raise ValueError('archive revision')
