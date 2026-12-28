"""Private archive reader, strictly December 2026 operating records."""
from pathlib import Path
import json,tarfile,zipfile,hashlib,gzip,sys
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime,timezone
from collections import defaultdict
root=Path(__file__).resolve().parents[1]
def need(x,msg):
    if not x:raise ValueError(msg)
def read(p):return json.loads((root/p).read_bytes())
def targets():
    w=read('raw115/wld.json')['accounts']['baseline']
    for x in w['ledger']+[w['position']]:
        for k in ('signal_observed_ms','entry_receipt_ms'):yield 'WLD',x[k]
    for x in read('receive52.json')['rows']:
        for k in ('inputs_by','entry_print'):yield 'ALGO',x[k]
def filename(inst,t):
    date=datetime.fromtimestamp(t/1000,timezone.utc).date().isoformat()
    need(date.startswith('2026-12-'),'scope')
    return f'{inst}-USDT-SWAP-L2orderbook-400lv-{date}.tar.gz'
def extract(args):
    zpath,name,member,pin,times,out=args
    with zipfile.ZipFile(zpath) as z:
        with z.open(member) as f:need(hashlib.file_digest(f,'sha256').hexdigest()==pin,'archive')
        with z.open(member) as f,tarfile.open(fileobj=f,mode='r|gz') as a:
            m=a.next()
            need(m.isfile() and m.name==name[:-7]+'.data','member')
            todo=sorted(times,reverse=True)
            result={}
            prev=0
            lines=[]
            for line in a.extractfile(m):
                t=int(line.split(b'"ts":"',1)[1][:13])
                need(t>=prev,'order')
                if t>prev:
                    while todo and prev>todo[-1]+1000:
                        key=todo.pop()
                        path=out/f'{key}.gz'
                        need(lines,'snapshot')
                        with gzip.GzipFile(filename=str(path),mode='wb',mtime=0,compresslevel=2) as g:
                            g.write(b''.join(lines)+line)
                        result[key]=[name,prev,t,hashlib.sha256(path.read_bytes()).hexdigest()]
                    if not todo:break
                if b'"action":"snapshot"' in line:lines=[]
                lines.append(line)
                prev=t
            need(not todo,'incomplete')
            return result
def run(folder,out):
    out.mkdir(exist_ok=True)
    names={Path(m).name:(p,m) for p in folder.rglob('Meridian_OKX_L2_Dezember_Teil*.zip') for m in zipfile.ZipFile(p).namelist()}
    pins=root/'old/l235/manifest.json'
    need(hashlib.sha256(pins.read_bytes()).hexdigest()=='77f88fbe4330f53e1657ba2c6f0a4b490013bfc543d1e1b7a0dd217d8556d770','manifest')
    index={x['file']:x['sha256'] for x in read(pins)}
    groups=defaultdict(set)
    for inst,t in targets():
        n=filename(inst,t)
        if n in index:groups[n].add(t)
    jobs=[(names[n][0],n,names[n][1],index[n],ts,out) for n,ts in groups.items()]
    with ProcessPoolExecutor(max_workers=4) as pool:
        result={k:v for batch in pool.map(extract,jobs) for k,v in batch.items()}
    (out/'index.json').write_text(json.dumps(result,sort_keys=True,indent=2))
    print(len(result))
if __name__=='__main__':run(Path(sys.argv[1]),Path(sys.argv[2]))
