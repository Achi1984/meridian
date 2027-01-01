from inputs280 import *
def daily():
    for s,bar in [('ALGO','1m'),('BTC','15m'),('BTC','1d')]:
        for day in range(1,32):
            yield f'daily/klines/{s}USDT/{bar}/{s}USDT-{bar}-2026-12-{day:02}.zip'
if __name__=='__main__':
    with ThreadPoolExecutor(12) as pool:
        list(pool.map(fetch,daily()))
