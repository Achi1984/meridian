"""Offline only. First timestamp after a fixed event, plus one distinct successor."""
from pathlib import Path
import json,gzip,tarfile,sys
from collections import defaultdict
from datetime import datetime,timezone
from concurrent.futures import ProcessPoolExecutor
BASE=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(BASE/'end35'))
DELAYS=(100,500,1000,3000)
from extract35 import sha,check
from analysis35 import pinned
from verify35 import read
def events():
    data=json.loads(read(BASE/'events40.json','422b338045345de9056de8302ecfb3211634f6321313b851a749eba6ec273640'))
    return data
def collect(args):
    folder,out,inst,date,refs,expected=args
    name=f'{inst}-L2orderbook-400lv-{date}.tar.gz'
    path=folder/name
    check(sha(path)==expected[name])
    stream=[]
    remaining=sorted(refs,reverse=True)
    results={}
    previous=0
    after=None
    with tarfile.open(path,'r|gz') as f:
        m=f.next()
        check(m.isfile() and m.name==name[:-7]+'.data')
        for line in f.extractfile(m):
            t=int(line.split(b'"ts":"',1)[1][:13])
            check(t>=previous)
            if after is not None and t>after:
                refs=[]
                while remaining and remaining[-1]<after:refs.append(remaining.pop())
                ref=refs[0]
                target=out/f'{inst}_{ref}.gz'
                with gzip.GzipFile(filename=str(target),mode='wb',mtime=0) as w:
                    w.writelines(stream)
                    w.write(line)
                for r in refs:results[r]=dict(file=target.name,sha=sha(target),after=after,follow=t,source=name)
                after=None
                if not remaining:break
            if t>remaining[-1] and after is None:after=t
            if b'"action":"snapshot"' in line and previous < t:stream=[]
            stream.append(line)
            previous=t
    check(not remaining)
    return results
def build(folder,out):
    expected={f['file']:f['sha256'] for f in pinned('manifest.json')}
    groups=defaultdict(set)
    data=events()
    for symbol,refs in [('ALGO',[r['at'] for r in data['algo']]),('WLD',[r['stop'] for r in data['wld'] if r['stop']])]:
        for t in (ref+d for ref in refs for d in DELAYS):
            groups[symbol+'-USDT-SWAP',datetime.fromtimestamp(t/1000,timezone.utc).date().isoformat()].add(t)
    out.mkdir(exist_ok=True)
    with ProcessPoolExecutor(4) as pool:
        rows=list(pool.map(collect,[(folder,out,*key,refs,expected) for key,refs in groups.items()]))
    (out/'manifest.json').write_text(json.dumps({k:v for r in rows for k,v in r.items()},sort_keys=True,indent=2))
if __name__=='__main__':build(*map(Path,sys.argv[1:]))
