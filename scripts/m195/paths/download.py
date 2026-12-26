"""Public historical ALGO minute panels for #2625. Reads no credentials."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import csv, hashlib, json, math, sys, subprocess, time
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'m19'))
from ledger import guard
STEP=60000
END=1797811200000
PARTS=[(0,300),(300,300),(600,121)]
def fetch(job):
    folder,t,offset,n=job
    start=t+offset*STEP
    end=start+n*STEP
    guard(t,end)
    if end>END:raise ValueError(end)
    path=folder/f'{t}-{offset}.json'
    if path.exists():return
    url=f'https://www.okx.com/api/v5/market/history-candles?instId=ALGO-USDT-SWAP&bar=1m&after={end}&limit={n}'
    for i in range(5):
        guard()
        try:
            p=subprocess.run(['curl','-fsSL','--max-time','20',url],capture_output=True,check=True)
            data=json.loads(p.stdout)['data']
            if sorted(int(r[0]) for r in data)!=list(range(start,end,STEP)) or not all(r[-1]=='1' for r in data):raise ValueError('incomplete')
            guard()
            path.write_text(json.dumps(data))
            return
        except Exception as e:
            if i>=4:
                print('failed',path,e,flush=True)
                return
            time.sleep(2**i)
def run(old,root):
    guard()
    names=sorted(int(p.stem) for p in (old/'one').glob('*.json'))
    guard(*names)
    if len(names)!=123:raise ValueError('window count')
    chunks=root/'chunks'
    chunks.mkdir(parents=True,exist_ok=True)
    (root/'paths').mkdir(exist_ok=True)
    with ThreadPoolExecutor(10) as pool:
        list(pool.map(fetch,[(chunks,t,a,n) for a,n in PARTS for t in names]))
    return names
if __name__=='__main__':
    old,root=map(Path,sys.argv[1:])
    names=run(old,root)
    print('done',len(names))
