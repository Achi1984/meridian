"""Public archives only for the six additional markets, #2447."""
import sys,csv
from pathlib import Path
from statistics import median
from extra75 import EXTRA,MONTHS,load
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'m1440'),str(ROOT/'m1470')]
from archive import fetch,ThreadPoolExecutor
from collect70 import gather

def longs(b,btc):
    i=97
    while i+32<len(b):
        o,h,l,x,v=b[i-1]
        if (h>=1.02*b[i-4][0] and x<o and x<=.995*h and
                v>=1.5*median(row[4] for row in b[i-97:i-1])):
            if btc[i-1][3]>=btc[i-5][3] and x>l+.25*(h-l):
                yield i
            i+=32
        else:
            i+=1


if __name__=='__main__':
    root=Path('raw')
    root.mkdir(exist_ok=True)
    jobs=[(c,m,k) for c in EXTRA+['BTC'] for m in MONTHS for k in ('15m','fundingRate') if c!='BTC' or k=='15m']
    with ThreadPoolExecutor(8) as pool:
        (root/'manifest').write_text('\n'.join(pool.map(fetch,jobs))+'\n')
        targets=[]
        for m in MONTHS:
            start,btc,_,_=load(root,'BTC',m)
            for c in EXTRA:
                try:
                    _,bars,_,_=load(root,c,m)
                except (FileNotFoundError,ValueError):
                    continue
                targets.extend((c,start//1000+i*900) for i in longs(bars,btc))
        with (root/'oi.csv').open('w') as f:
            csv.writer(f,lineterminator='\n').writerows(pool.map(gather,targets))
