"""Public first-of-month liquidation samples, no extrapolation."""
import csv,gzip,subprocess
from pathlib import Path
from hashlib import sha256
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime,timezone

def fetch(pair):
    sym,d=pair
    path=Path(f'direct/{sym}-{d}.gz')
    path.parent.mkdir(exist_ok=True)
    if not path.exists():
        url='https://datasets.tardis.dev/v1/binance-futures/liquidations/'+d.replace('-','/')+'/'+sym+'USDT.csv.gz'
        tmp=path.with_suffix('.tmp')
        r=subprocess.run(['curl','-fsSL','--max-time','35','--retry','1',url,'-o',str(tmp)],capture_output=True)
        if r.returncode:
            print(pair,r.stderr.decode()[:60],flush=True)
            return 'missing'
        tmp.replace(path)
    gzip.decompress(path.read_bytes())
    return sha256(path.read_bytes()).hexdigest()

def collect_days():
    pairs=[(s,f'{y}-{m:02}-01') for s in ('ALGO','ADA','XLM','XRP','DOT')
           for y in ([2024,2025,2026] if s=='ALGO' else [2026]) for m in range(1,12)]
    with ThreadPoolExecutor(5) as pool:
        out=dict(zip(pairs,pool.map(fetch,pairs)))
    p=Path('direct_pins.csv')
    data='symbol,day,sha256\n'+''.join(f'{s},{d},{h}\n' for (s,d),h in out.items())
    if p.exists() and p.read_text()!=data:
        raise ValueError('revised sample')
    p.write_text(data)
    return out

if __name__=='__main__':
    collect_days()
