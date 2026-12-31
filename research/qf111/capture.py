"""Supplemental public books. The QF81 producer writes its original file directly."""
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import sys
import time

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'qf71'))
from observe import MIN, now, read


def sample(source,slot):
    start=now()
    keys=('ALGO:book','WLD:book')
    with ThreadPoolExecutor(2) as pool:
        obs=dict(zip(keys,pool.map(read,keys)))
    return dict(schema=1,source=source,ms=start//MIN*MIN,start=start,
                trigger=slot,obs=obs)


def follow(path,pid,source):
    with open(path,'rb') as f:
        while True:
            pos=f.tell()
            line=f.readline()
            if line.endswith(b'\n'):
                r=json.loads(line)
                if r['source']!=source:
                    raise ValueError('source')
                yield r
                continue
            f.seek(pos)
            try:
                os.kill(pid,0)  # Check producer existence without sending a signal.
            except ProcessLookupError:
                if f.tell()!=os.fstat(f.fileno()).st_size:
                    if line:
                        raise ValueError('partial observation')
                    continue
                break
            time.sleep(.1)


def capture(r):
    # Fixed half-second delay for exchange timestamp resolution, then a
    # second scheduled sample half a minute after QF81's :08 target.
    start=now()
    for target in (start+500,r['ms']+38000):
        if target<start:
            continue
        while now()<target:
            time.sleep(min(.2,max(0,(target-now())/1000)))
        if now()>=r['ms']+MIN:
            break
        print(json.dumps(sample(r['source'],r['ms']),allow_nan=False,separators=(',',':')),flush=True)


if __name__=='__main__':
    path,pid,source=sys.argv[1:]
    for row in follow(path,int(pid),source):
        capture(row)
