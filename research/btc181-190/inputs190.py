import os,sys
from pathlib import Path
sys.path.insert(0,str(Path('../btc171-180').resolve()))
from sources import collect,urls

def get():
    prefix='monthly/klines/BTCUSDT/15m/BTCUSDT-15m-'
    keys=[prefix+k.split('-1m-')[1] for k in urls() if '-1m-' in k]
    for sym in ['ADA','XLM']:
        keys.extend(k.replace('ALGO',sym) for k in urls() if 'ALGO' in k and ('2026-' in k or '1m-2025-12' in k))
    add=collect(keys)
    here=Path.cwd()
    try:
        os.chdir('../btc171-180')
        base=collect(urls())
        return {**add,**{k:v.resolve() for k,v in base.items()}}
    finally:
        os.chdir(here)

if __name__=='__main__':
    get()
