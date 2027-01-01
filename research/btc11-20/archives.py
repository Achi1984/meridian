from fetch import COINS,source,get
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import itertools

def record(url):
    path,digest=get(url)
    return digest+' '+url

def urls():
    for s,k in itertools.product(COINS,('klines','markPriceKlines','fundingRate')):
        if s=='BTC' and k!='klines':
            continue
        months=['2026-%02d'%i for i in range(1,12)]
        if k=='klines':
            months=({'BTC':['2025-11','2025-12'],'ALGO':['2025-12']}.get(s,[])+months)
        for month in months:
            yield source(s,k,month)

if __name__=='__main__':
    with ThreadPoolExecutor(12) as pool:
        out=list(pool.map(record,urls()))
    if Path('pins.txt').read_text().splitlines()!=out:
        raise ValueError('archive revision')
    print(len(out),'verified')
