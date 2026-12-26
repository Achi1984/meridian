"""Populate the fixed pre-2024 monthly phase cache. Validate before analysis."""
from pathlib import Path
import subprocess
from concurrent.futures import ThreadPoolExecutor
import sys
import phases185
from history import guard

def acquire(root):
    guard(phases185.START)
    folder=Path(root)/'m19185/phase'
    folder.mkdir(parents=True,exist_ok=True)
    names=[]
    for symbol in ('BTCUSDT','ETHUSDT'):
        for m in ['2020-12']+[f'{y}-{k:02}' for y in range(2021,2024) for k in range(1,13)]:
            for suffix in ('','.CHECKSUM'):
                names.append((symbol,f'{symbol}-1d-{m}.zip{suffix}'))
    def fetch(item):
        symbol,name=item
        url=f'https://data.binance.vision/data/futures/um/monthly/klines/{symbol}/1d/{name}'
        if not (folder/name).exists():
            raw=subprocess.check_output(['curl','-fsSL','--max-time','30','--retry','2',url])
            (folder/name).write_bytes(raw)
    with ThreadPoolExecutor(8) as pool:
        list(pool.map(fetch,names))
    for symbol in ('BTC','ETH'):
        phases185._early(root,symbol)

if __name__=='__main__':
    acquire(Path(sys.argv[1]))
