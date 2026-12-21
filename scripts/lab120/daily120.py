"""Public Binance USD-M daily bars for BTC and point-in-time cap50 constituents."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import json
from data108 import get,Absent,archive96,BASE,WRAPPERS,ms,rows,stamp
from cap114 import fetch
from urllib.request import urlopen,Request
from math import isfinite

def daily(c):
    symbol=WRAPPERS.get(c,c)+'USDT'
    data,checks={},{}
    for y,m in [(y,m) for y in range(2024,2027) for m in range(1,13) if (y,m)<(2026,12)]:
        url=f'{BASE}/klines/{symbol}/1d/{symbol}-1d-{y}-{m:02d}.zip'
        try:
            for r in rows(url,checks):
                t=ms(r[0])
                x=float(r[4])
                if t%86400000 or t in data or not isfinite(x) or x<=0 or ms(r[6])!=t+86400000-1:
                    raise ValueError('bad daily bar '+c)
                if float(r[5])>0:
                    data[t]=x
        except Absent:
            continue
    return c,data,checks

if __name__=='__main__':
    out=Path('daily')
    out.mkdir(exist_ok=True)
    cap=json.loads((Path(__file__).parents[1]/'lab114/cap50.json').read_text())
    archive96.download=get
    for t in (stamp(2026,12),stamp(2026,12,22)):
        try:
            (out/f'{t}.json').write_text(json.dumps(fetch(t)))
        except Exception as e: print('cap unavailable',e)
    try:
        req=Request('https://api.alternative.me/fng/?limit=1100&format=json',headers={'User-Agent':'Meridian-Research/1.0'})
        with urlopen(req,timeout=12) as r:
            values=json.load(r)['data']
            (out/'sentiment.json').write_text(json.dumps({row['timestamp']:int(row['value']) for row in values}))
    except Exception as e: print('sentiment unavailable',e)
    all_bars,digests={},{}
    with ThreadPoolExecutor(18) as pool:
        for c,b,h in pool.map(daily,sorted({'BTC'}|{c for d in cap.values() for c in d['members']})):
            all_bars[c]=b
            digests.update(h)
            print(c,len(b),flush=True)
    if len(all_bars['BTC'])!=1065: raise ValueError('BTC coverage')
    (out/'daily120.json').write_text(json.dumps(all_bars,separators=(',',':'),sort_keys=True))
    (out/'checksums.json').write_text(json.dumps(digests,sort_keys=True))
