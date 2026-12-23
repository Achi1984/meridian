"""Public funding timestamps bracketing the original event windows."""
import json
import urllib.request
from pathlib import Path
from time import sleep

def get(symbol, end):
    url=f'https://api.bybit.com/v5/market/funding/history?category=linear&symbol={symbol}&endTime={end}&limit=200'
    with urllib.request.urlopen(url,timeout=20) as f:
        data=json.load(f)
    if data['retCode']!=0:
        raise ValueError(data['retMsg'])
    return [int(x['fundingRateTimestamp']) for x in data['result']['list'] if x['symbol']==symbol]

def fetch():
    for coin in ('BTCUSDT','ETHUSDT'):
        times=sorted(r['start'] for p in Path('.').glob('books?.jsonl') for r in map(json.loads,p.read_text().splitlines()) if r['coin']==coin)
        end=times[-1]+86400000
        stamps=set()
        for i in range(40):
            page=get(coin,end)
            if not page or min(page)>=end:
                raise ValueError('pagination')
            stamps.update(page)
            end=min(page)-1
            if end<times[0]:
                break
            sleep(.25)
        for t in times:
            print(coin,t,max(x for x in stamps if x<t),min(x for x in stamps if x>=t),sep=',')

if __name__=='__main__':
    fetch()
