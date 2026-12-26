"""Reconstruct synchronized 15m candles in UTC. No gap filling."""
import csv, io, zipfile, hashlib, json, math, sys
from pathlib import Path
import numpy as np
from fetch import dates,guard,names,PAIRS

STEP=900000
END=1797811200000
def first(s):
    return 1714521600000 if s=='ENA' else 1704067200000

def parse(row,unit):
    t,rem=divmod(int(row[0]),unit)
    if rem or t%STEP or t>=END or int(row[6])!=(t+STEP)*unit-1:
        raise ValueError(('invalid time',row[:7]))
    o,h,l,c,v,b=map(float,[*row[1:6],row[9]])
    if not (0<l<=min(o,c)<=max(o,c)<=h<math.inf and 0<=b<=v<math.inf and math.isfinite(o) and math.isfinite(c)):
        raise ValueError(('bad OHLCV',row))
    return t,o,c,v,b

def build(root,s,m,verify=True):
    guard()
    candles=[]
    for d in dates(s):
        guard()
        n,_=names(s,m,d)
        p=root/'cache'/n
        raw=p.read_bytes()
        if verify and p.with_suffix('.zip.CHECKSUM').read_text().split()[0]!=hashlib.sha256(raw).hexdigest():
            raise ValueError(n)
        unit=1000 if m=='spot' and d>='2025-01' else 1
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            fn,=z.namelist()
            if fn!=n.split('-',1)[1][:-4]+'.csv': raise ValueError(fn)
            for x in csv.reader(io.StringIO(z.read(fn).decode())):
                if x[0]=='open_time':continue
                candles.append(parse(x,unit))
    t,o,c,v,b=np.asarray(candles).T
    t=t.astype('int64')
    grid=np.arange(first(s),END,STEP)
    if not np.array_equal(t,grid):
        raise ValueError((s,m,len(t),len(grid),np.setdiff1d(grid,t)[:8]))
    guard()
    out=root/(s+'_'+m+'.npz')
    tmp=out.with_suffix(".tmp.npz")
    np.savez(tmp,time=t,open=o,close=c,volume=v,buy=b)
    tmp.replace(out)
    print(out.name,len(t),int((v==0).sum()),flush=True)
    return dict(symbol=s,source=m,rows=len(t),zero_volume=int((v==0).sum()),sha256=hashlib.sha256(out.read_bytes()).hexdigest())

if __name__=='__main__':
    guard()
    root=Path(sys.argv[1])
    result=[build(root,s,m) for s,m in PAIRS]
    p=Path(__file__).with_name('manifest.json')
    if p.exists() and json.loads(p.read_text())!=result: raise ValueError('panel changed')
    p.write_text(json.dumps(result,indent=2)+'\n')
