"""Public ALGO history. Cache outside the repo. No trading credentials."""
from pathlib import Path
import numpy as np
import sys, csv, io, json, zipfile, hashlib, subprocess
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'m19'))
from ledger import guard
DATES=[f'{y}-{m:02}' for y in range(2021,2027) for m in range(1,13) if (y,m)<(2026,12)]+[f'2026-12-{i:02}' for i in range(1,21)]
def path(kind,tf,d):
    f=f'ALGOUSDT-{tf}-{d}.zip'
    market='spot' if kind=='spot' else 'futures/um'
    freq='monthly' if len(d)==7 else 'daily'
    return kind+'-'+f,f'https://data.binance.vision/data/{market}/{freq}/klines/ALGOUSDT/{tf}/{f}'
def fetch(job):
    root,kind,tf,d,ext=job
    guard()
    n,u=path(kind,tf,d)
    dest=root/'cache'/(n+ext)
    if dest.exists():return
    p=subprocess.run(['curl','-fsSL','--max-time','40','--retry','2',u+ext],capture_output=True)
    guard()
    if p.returncode or (not ext and not p.stdout.startswith(b'PK')):
        print('missing',dest.name,flush=True)
        return
    dest.write_bytes(p.stdout)
def build(root,kind,tf):
    arrays=[]
    for d in DATES:
        guard()
        n,_=path(kind,tf,d)
        p=root/'cache'/n
        raw=p.read_bytes()
        if hashlib.sha256(raw).hexdigest()!=Path(str(p)+'.CHECKSUM').read_text().split()[0]:raise ValueError(n)
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            fn,=z.namelist()
            if fn!=n.split('-',1)[1][:-4]+'.csv':raise ValueError(fn)
            src=z.read(fn)
        a=np.loadtxt(io.BytesIO(src),delimiter=',',usecols=(0,1,4,5,6,9),skiprows=int(not src[:1].isdigit()),ndmin=2)
        unit=1000 if kind=='spot' and d>='2025-01' else 1
        step=int(tf[:-1])*60000
        if not np.all(np.isfinite(a)) or np.any(a[:,5]<0) or np.any(a[:,3]<a[:,5]):raise ValueError(n)
        bad=a[:,4]!=a[:,0]+step*unit-1
        a[bad,3:]=0. # exclude truncated intervals from pressure windows
        a[:,0]/=unit
        arrays.append(a)
    a=np.concatenate(arrays)
    t=a[:,0].astype('int64')
    grid=np.arange(1609459200000,1797811200000,step)
    if not np.array_equal(t,grid):
        if not np.all(np.diff(t)>0) or not np.isin(t,grid).all():raise ValueError('bad timestamps')
        new=np.zeros((len(grid),6))
        new[:,1:3]=np.nan
        new[np.searchsorted(grid,t)]=a
        print('excluded missing',kind,tf,len(grid)-len(t))
        t,a=grid,new
    if not np.array_equal(t,grid):
        print('missing calendar',kind,tf,len(t),np.setdiff1d(np.arange(1609459200000,1797811200000,step),t)[:15])
        raise ValueError('grid')
    f=root/('ALGO_'+kind+('_1m' if tf=='1m' else '')+'.npz')
    np.savez(f,time=t,open=a[:,1],close=a[:,2],volume=a[:,3],buy=a[:,5])
    print(f,len(t),flush=True)
if __name__=='__main__':
    guard()
    root=Path(sys.argv[1])
    (root/'cache').mkdir(parents=True,exist_ok=True)
    with ThreadPoolExecutor(10) as pool:
        for tf in ('15m','1m'):
            jobs=[(root,k,tf,d,ext) for d in DATES for k in ('spot','perp') for ext in ('','.CHECKSUM')]
            list(pool.map(fetch,jobs))
            for k in ('spot','perp'):
                build(root,k,tf)
