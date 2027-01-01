from pathlib import Path
import sys
sys.path.insert(0,str(Path('../btc171-180').resolve()))
from sources import fetch,collect,ThreadPoolExecutor

def keys():
    for y in range(2021,2027):
        for i in range(1,13):
            m=f'{y}-{i:02}'
            if '2021-06'<=m<='2026-11':
                yield f'monthly/klines/BTCUSDT/1d/BTCUSDT-1d-{m}.zip'
            if '2021-12'<=m<='2026-11':
                for s,t in [('BTC','15m'),('DOT','1m')]:
                    yield f'monthly/klines/{s}USDT/{t}/{s}USDT-{t}-{m}.zip'
                if i!=12:
                    yield f'monthly/fundingRate/DOTUSDT/DOTUSDT-fundingRate-{m}.zip'

if __name__=='__main__':
    with ThreadPoolExecutor(12) as pool:
        list(pool.map(fetch,keys()))
    collect(keys())
