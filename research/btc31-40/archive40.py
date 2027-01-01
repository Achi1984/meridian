from archive30 import series, record
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor

YEARS=range(2022,2027)

def urls():
    for y in YEARS:
        for s,k in [('BTC','5m'),('ALGO','5m'),('ALGO','fundingRate'),('ALGO','1m')]:
            yield from series(y,s,k)

if __name__=='__main__':
    with ThreadPoolExecutor(10) as ex:
        out=list(ex.map(record,dict.fromkeys(urls())))
    if Path('pins.txt').read_text().splitlines()!=out:
        raise ValueError('archive revision')
    print(len(out),'archives verified')
