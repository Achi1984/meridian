"""Fixed operating events only. Retain the full group at the first timestamp after arrival."""
import sys,json,gzip,tarfile
from pathlib import Path
from datetime import datetime,timezone
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
ROOT=Path(__file__).resolve().parents[1]
sys.path.extend(str(ROOT/p) for p in ('end35','end55'))
from analysis35 import pinned,sha,check
import receive52
LAG=1000
HOLD=14400000
def cut(args):
    folder,out,source,targets=args
    path=folder/source['file']
    check(sha(path)==source['sha256'])
    rows={}
    buf=[]
    last=0
    it=iter(sorted(targets))
    t0=next(it)
    end=None
    with tarfile.open(path,'r|gz') as f:
        m=f.next()
        check(m.isfile() and m.name==path.name[:-7]+'.data')
        for line in f.extractfile(m):
            t=int(line.split(b'"ts":"',1)[1][:13])
            check(last<=t)
            if end is not None and t>end:
                p=out/f'{t0}.gz'
                with gzip.GzipFile(filename=str(p),mode='wb',mtime=0) as w:
                    w.writelines(buf)
                    w.write(line)
                rows[t0]=dict(source=path.name,sha=sha(p),end=end,follow=t)
                t0=next(it,None)
                if t0 is None:break
                check(t0>t)
                end=None
            if t<t0 and b'"action":"snapshot"' in line:buf=[]
            if t>t0+LAG and end is None:end=t
            buf.append(line)
            last=t
    check(set(rows)==set(targets))
    return rows
def build(folder,out):
    groups=defaultdict(list)
    for r in receive52.run()['rows']:
        for t in (r['inputs_by'],r['at']+HOLD):
            date=datetime.fromtimestamp(t/1000,timezone.utc).date()
            groups[f'ALGO-USDT-SWAP-L2orderbook-400lv-{date}.tar.gz'].append(t)
    sources={m['file']:m for m in pinned('manifest.json')}
    out.mkdir(exist_ok=True)
    with ProcessPoolExecutor(3) as pool:
        parts=pool.map(cut,[(folder,out,sources[name],ts) for name,ts in groups.items()])
        data={t:x for part in parts for t,x in part.items()}
    check(len(data)==8)
    (out/'manifest.json').write_text(json.dumps(data,sort_keys=True,indent=2))
if __name__=='__main__':build(*map(Path,sys.argv[1:]))
