"""Known December ENA case only. Excluded from estimation."""
import json
from urllib.request import urlopen,Request
from pathlib import Path
from time import time

T=1797979500000
BAR=900000


def candles(coin):
    if time()>=1798761500:
        raise ValueError('reserved')
    url=f'https://www.okx.com/api/v5/market/history-candles?instId={coin}-USDT-SWAP&limit=6&after={T}&bar=15m'
    with urlopen(Request(url,headers={'User-Agent':'Meridian-paper/1','Accept':'application/json'}),timeout=12) as r:
        rows=json.load(r)['data']
    if len(rows)!=6 or any(int(row[0])!=T-j*BAR or row[-1]!='1' for j,row in enumerate(rows,1)):
        raise ValueError('timestamps')
    return rows


if __name__=='__main__':
    results={}
    for c in ('BTC','ENA'):
        try:
            results[c]=candles(c)
        except Exception as exc:
            results[c]=str(exc)
    Path('case.json').write_text(json.dumps(results))
