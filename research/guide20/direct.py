"""Reproduce the exact native 4h implementation used in #3593."""
from pathlib import Path
import sys,json
from concurrent.futures import ThreadPoolExecutor
from markets import MARKETS
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'guide-3586'))
from replay import load,replay


def run(key):
    s,y = key
    try:
        b,r,digest = load(s,y)
        trades = replay(b,r)
        for t in trades:
            t['stop'] = t['entry']-t['side']*(t['risk']-.0016*t['entry'])
            t['lane'] = 'trend'
        return [s,y,len(b),len(r),digest,trades]
    except Exception as exc:
        return [s,y,'ERROR',repr(exc)]


if __name__ == '__main__':
    group = int(sys.argv[1])
    keys = [(s+'USDT',y) for s in MARKETS[group::4] for y in (2024,2025,2026)]
    with ThreadPoolExecutor(3) as pool:
        for record in pool.map(run,keys):
            print('META',json.dumps(record[:5]))
            if len(record)==6:
                for trade in record[-1]:
                    print('FILL',record[0],record[1],json.dumps(trade,separators=(',',':')))
