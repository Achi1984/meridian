from pathlib import Path
import sys
sys.path.insert(0,str(Path('../btc171-180').resolve()))
from sources import collect,fetch,ThreadPoolExecutor
coins='SOL LINK AVAX NEAR ADA XLM XRP DOT'.split()
def keys():
    for y in range(2022,2027):
        for m in range(13):
            d=f'{y}-{m:02}' if m else f'{y-1}-12'
            for s in ['ALGO']+(coins if y==2026 and m!=12 else []):
                yield f'monthly/klines/{s}USDT/1m/{s}USDT-1m-{d}.zip'
                if m:
                    yield f'monthly/fundingRate/{s}USDT/{s}USDT-fundingRate-{d}.zip'
            yield f'monthly/klines/BTCUSDT/15m/BTCUSDT-15m-{d}.zip'
    for y in range(2021,2027):
        for m in range(1,13):
            yield f'monthly/klines/BTCUSDT/1d/BTCUSDT-1d-{y}-{m:02}.zip'
if __name__=='__main__':
    with ThreadPoolExecutor(12) as pool:
        list(pool.map(fetch,sorted(set(keys()))))
