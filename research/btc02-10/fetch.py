from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from hashlib import sha256
import subprocess
import itertools
COINS='BTC ETH DOGE SOL STX 1000PEPE ALGO'.split()
ROOT='https://data.binance.vision/data/futures/um/monthly/'
def source(c,k,m):
    s=c+'USDT'
    step='5m' if k!='fundingRate' else k
    return ROOT+f'{k}/{s}/'+('5m/' if step=='5m' else '')+f'{s}-{step}-{m}.zip'

def get(url):
    path=Path('data')/url.split('monthly/')[1].replace('/','_')
    path.parent.mkdir(exist_ok=True)
    for x in (path,Path(str(path)+'.CHECKSUM')):
        if not x.exists():
            tmp=x.with_suffix(x.suffix+'.tmp')
            subprocess.run(['curl','-fsSL','--max-time','35','--retry','2',url+('.CHECKSUM' if x!=path else ''),'-o',str(tmp)],check=True)
            tmp.rename(x)
    h=sha256(path.read_bytes()).hexdigest()
    if h!=Path(str(path)+'.CHECKSUM').read_text().split()[0]:
        raise ValueError(url)
    return path,h

if __name__=='__main__':
    urls=[source(c,k,'2025-%02d'%m) for c,k,m in itertools.product(COINS,['klines','markPriceKlines','fundingRate'],range(1,13)) if c!='BTC' or k=='klines']+[source('BTC','klines','2024-12')]
    def task(u):
        try:return get(u)[1]+' '+u
        except Exception as e:
            print(e,flush=True)
            return ''
    with ThreadPoolExecutor(10) as ex:
        out=list(ex.map(task,urls))
    print(len(out),out.count(''))
    if '' in out: raise ValueError('incomplete')
    if out!=Path('sources.txt').read_text().splitlines(): raise ValueError('archive revision')
