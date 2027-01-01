from archive30 import series, get
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from archive40 import YEARS

def urls(y):
    return [s.replace('/klines/', '/markPriceKlines/') for s in series(y,'ALGO','1m')]

def pin(u):
    return get(u)[1]+' '+u

if __name__=='__main__':
    with ThreadPoolExecutor(8) as pool:
        out=list(pool.map(pin,[u for y in YEARS for u in urls(y)]))
    print(*out,sep='\n')
