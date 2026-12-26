"""Verify publication checksums as an independent control."""
from inputs import CACHE, SYMBOLS, panel, required, guard, digest
from concurrent.futures import ThreadPoolExecutor
import subprocess

def check(job):
    p,url=job
    guard()
    f=p.with_suffix('.sha256')
    if not f.exists():
        r=subprocess.run(['curl','-fsSL','--max-time','20','--retry','1',url+'.CHECKSUM'],capture_output=True)
        guard()
        if r.returncode:return False
        f.write_bytes(r.stdout)
    h,n=f.read_text().split()
    if n.lstrip('*')!=p.name:raise ValueError(n)
    if p.exists() and digest(p)!=h:raise ValueError(p)
    return True

if __name__=='__main__':
    guard()
    CACHE.mkdir(exist_ok=True)
    jobs={}
    for s in SYMBOLS:
        b,_,ii=panel(s)
        jobs.update((p,url) for p,url in required(s,b,ii) if p.suffix=='.zip')
    with ThreadPoolExecutor(8) as pool:
        n=sum(pool.map(check,jobs.items()))
        if n!=len(jobs):raise ValueError((n,len(jobs)))
        print(n,len(jobs))
