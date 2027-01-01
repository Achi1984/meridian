from pathlib import Path
import sys
from concurrent.futures import ThreadPoolExecutor
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/d) for d in ('btc91-100','btc02-10')]
from fetch100 import source as daily,fetch
from fetch import source,get
days=[Path(line.split()[1]).stem for line in (ROOT/'btc101-110/pins.txt').read_text().splitlines()]

def pin(d):
    u=source('BTC','fundingRate',d[:7])
    h=get(u)[1]
    return h+' '+u+'\n'+fetch(daily(d,'metrics'))+'\n'

if __name__=='__main__':
    with ThreadPoolExecutor(5) as pool:
        out=''.join(pool.map(pin,days))
    path=Path('pins.txt')
    if path.exists() and path.read_text()!=out:
        raise ValueError('revised source')
    path.write_text(out)
