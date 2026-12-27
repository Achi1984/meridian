"""Read-only, local OKX 400-level daily tar.gz. Preserve raw lines from
preceding snapshot through first strictly later exchange timestamp."""
from pathlib import Path
from datetime import datetime,timezone
import sys,json,hashlib,gzip,tarfile,concurrent.futures
import verify35
def check(ok):
    if not ok: raise ValueError('bad or missing L2 evidence')
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def process(job):
    path,out,inst,date,times=job
    filename=f'{inst}-L2orderbook-400lv-{date}.tar.gz'
    src=path/filename
    start=int(datetime.fromisoformat(date+'T00:00:00+00:00').timestamp())*1000
    prefix=('{"instId":"'+inst+'","action":"').encode()
    prev=start
    left=sorted(times)
    segments={}
    lines=[]
    n=snap=0
    with gzip.open(src,'rb') as gz,tarfile.open(fileobj=gz,mode='r|') as tf:
        member=tf.next()
        check(member.isfile() and member.name==filename[:-7]+'.data')
        stream=tf.extractfile(member)
        for raw in stream:
            n+=1
            ts=int(raw.split(b'"ts":"',1)[1][:13])
            check(raw.startswith(prefix) and prev<=ts<start+86400000)
            if n==1:first=ts
            if left and ts>left[0]:
                while left and ts>left[0]:
                    target=left.pop(0)
                    check(lines and prev<target+1)
                    part=out/f'{inst}_{target}.jsonl.gz'
                    with gzip.GzipFile(filename=str(part),mode='wb',mtime=0,compresslevel=2) as f:
                        f.writelines(lines)
                        f.write(raw)
                    segments[target]=dict(file=part.name,sha256=sha(part),lines=len(lines)+1)
            if b'"action":"snapshot"' in raw:
                snap+=1
                lines=[]
            if left:lines.append(raw)
            prev=ts
        check(not left and tf.next() is None)
        while gz.read(1048576):pass
    print(filename,n,snap,len(segments),flush=True)
    return dict(file=filename,sha256=sha(src),bytes=src.stat().st_size,first=first,last=prev,rows=n,snapshots=snap,
        url='https://static.okx.com/cdn/okx/match/orderbook/pro/L2/400lv/daily/'+date.replace('-','')+'/'+filename,
        segments=segments)
def main(path,out):
    verify35.run()
    groups={}
    for r in verify35.rebuild()[0]:
        key=r['instrument'],r['utc_date']
        t=datetime.fromisoformat(r['reference_utc'])
        groups.setdefault(key,set()).add(int(t.timestamp())*1000+t.microsecond//1000)
    out.mkdir(exist_ok=True)
    with concurrent.futures.ProcessPoolExecutor(4) as pool:
        result=list(pool.map(process,[(path,out,*key,times) for key,times in groups.items()]))
    (out/'manifest.json').write_text(json.dumps(result,indent=2))
if __name__=='__main__':main(*map(Path,sys.argv[1:]))
