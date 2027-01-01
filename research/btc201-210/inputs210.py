from pathlib import Path
import sys
sys.path.insert(0,str(Path('../btc171-180').resolve()))
from sources import collect

def keys():
    for y in (2022,2023):
        for m in [f'{y-1}-12']+[f'{y}-{i:02}' for i in range(1,12)]:
            for sym,bar in [('ALGOUSDT','1m'),('BTCUSDT','1d'),('BTCUSDT','15m')]:
                yield f'monthly/klines/{sym}/{bar}/{sym}-{bar}-{m}.zip'
            if not m.endswith('-12'):
                yield f'monthly/fundingRate/ALGOUSDT/ALGOUSDT-fundingRate-{m}.zip'
        yield f'monthly/klines/BTCUSDT/1d/BTCUSDT-1d-{y-1}-11.zip'

if __name__=='__main__':
    collect(keys())
