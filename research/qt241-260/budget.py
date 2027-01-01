"""Offline inventory for closed bzip2 files. No data removal or network."""
import argparse
import bz2
from hashlib import sha256
import json
from pathlib import Path
from compact import decode, record


def inventory(folder):
    files = []
    last = -1
    for path in sorted(folder.glob('*.bz2')):
        h = sha256()
        first = None
        with bz2.open(path,'rb') as src:
            for n,line in enumerate(decode(src),1):
                t,_ = record(line)
                if t < last:
                    raise ValueError('time reversal or overlapping segments')
                if first is None:
                    first=t
                last=t
                h.update(line)
        files.append(dict(name=path.name,first=first,last=t,count=n,
                          size=path.stat().st_size,sha256=h.hexdigest()))
    if not files or last <= files[0]['first']:
        raise ValueError('need nonzero interval')
    return files


def budget(rows):
    size=sum(r['size'] for r in rows)
    # Between-segment pauses don't reduce measured throughput.
    span=sum(r['last']-r['first'] for r in rows)
    if span<=0:
        raise ValueError('short segments')
    base=size*90*86400000/span/1e9
    return dict(events=sum(r['count'] for r in rows),archive_bytes=size,
                gaps_over_5s=sum(b['first']-a['last']>5000 for a,b in zip(rows,rows[1:])),
                archive_90d_GB=round(base,3),double_rate_GB=round(2*base,3))


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('action',choices=['seal','verify'])
    p.add_argument('directory',type=Path)
    p.add_argument('manifest',type=Path)
    args=p.parse_args()
    rows=inventory(args.directory)
    report=budget(rows)
    if args.action=='seal':
        with args.manifest.open('x') as out:
            json.dump(rows,out,indent=2)
    elif rows!=json.loads(args.manifest.read_text()):
        raise ValueError('changed file set')
    print(json.dumps(report))
