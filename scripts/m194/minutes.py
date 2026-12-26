"""One-minute OKX history on signal windows. Never forward fill."""
from pathlib import Path
import math,sys,subprocess,json,time
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'m19'))
from ledger import guard
def read(root,t):
    guard(t)
    path=root/f'{t}.json'
    if path.exists():return
    for attempt in range(3):
        guard()
        u=f'https://www.okx.com/api/v5/market/history-candles?instId=ALGO-USDT-SWAP&bar=1m&after={t+256*60000}&limit=256'
        p=subprocess.run(['curl','-fsSL','--max-time','20',u],capture_output=True)
        if p.returncode==0:
            try:
                raw=json.loads(p.stdout)['data']
                d={int(x[0]):float(x[1]) for x in raw if x[-1]=='1'}
                if sorted(d)==list(range(t,t+256*60000,60000)) and all(math.isfinite(x) and x>0 for x in d.values()):
                    path.write_text(json.dumps(d,sort_keys=True))
                    return
            except (ValueError,KeyError):pass
        time.sleep(2**attempt)
    print('missing',t,flush=True)
def fetch(root,ts):
    guard()
    root.mkdir(exist_ok=True,parents=True)
    with ThreadPoolExecutor(5) as pool:list(pool.map(lambda t:read(root,t),sorted(set(ts))))
if __name__=='__main__':
    from algo import load,candidates,pressure,select,STEP,END
    root=Path(sys.argv[1])
    b,r,start=load(root)
    sig=select(candidates(b),*pressure(root))
    fetch(root/'one',[b[i]['time'] for i,x in sig.items() if b[i]['time']>=start and x==1 and i+17<len(b)])
