"""Public Binance Vision spot 15m archive. Only probe December if October exists."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import subprocess,sys,csv
HERE=Path(__file__).resolve().parent
BASE=HERE.parents[1]/'m19'
sys.path.insert(0,str(BASE))
from ledger import guard
DATES=['2026-10','2026-11']+[f'2026-12-{i:02}' for i in range(1,21)]

def candidates():
    guard()
    with (BASE/'coverage.csv').open() as f:
        return [r['symbol'] for r in csv.DictReader(f) if r['binance']=='full']

def filename(s,d):
    return f'{s}USDT-15m-{d}.zip'

def get(pair):
    root,s,d=pair
    guard()
    p=root/filename(s,d)
    if p.exists():return True
    freq='daily' if len(d)>7 else 'monthly'
    url=f'https://data.binance.vision/data/spot/{freq}/klines/{s}USDT/15m/{p.name}'
    proc=subprocess.run(['curl','-fsSL','--retry','1','--max-time','25',url],capture_output=True)
    guard()
    if not proc.returncode and proc.stdout.startswith(b'PK'):
        p.write_bytes(proc.stdout)
        return True
    print(s,d,proc.stderr[:80],flush=True)
    return False

def run(root):
    guard()
    root.mkdir(exist_ok=True,parents=True)
    with ThreadPoolExecutor(18) as pool:
        sym=candidates()
        valid=[s for s,ok in zip(sym,pool.map(get,[(root,s,DATES[0]) for s in sym])) if ok]
        print('available',len(valid),valid,flush=True)
        list(pool.map(get,[(root,s,d) for s in valid for d in DATES[1:]]))

if __name__=='__main__':run(Path(sys.argv[1]))
