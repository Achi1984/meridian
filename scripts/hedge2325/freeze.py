"""Optional extraction from #2317. Run here with path to the archive directory."""
import csv, gzip, hashlib, json, sys
from pathlib import Path
from collections import defaultdict

def extract(src):
    for line in Path('inputs.sha256').read_text().splitlines():
        sha,name=line.split()
        assert hashlib.sha256((src/name).read_bytes()).hexdigest()==sha
    raw={}
    for i in range(4):
        with gzip.open(src/f'weekexit{i}.gz','rt') as f:
            for d,c,q,m,e,_ in map(json.loads,f):
                raw[d,c]=[q[0][0],q[-1][0],m[1:],e]
    days=defaultdict(list)
    with (src/'entries.csv').open() as f:
        for r in csv.DictReader(f):
            if int(r['pair_eth']):
                d=r['day']
                if not days[d]:
                    days[d].append(['ETHUSDT',0,0,*raw[d,'ETHUSDT']])
                days[d].append([r['coin'],int(r['pair_eth']),float(r['distance']),*raw[d,r['coin']]])
    assert len(days)==93
    for i in range(10):
        with open(f'weeks{i}.jsonl','w') as f:
            for d in sorted(days)[i::10]:
                print(json.dumps([d,days[d]],separators=(',',':'),allow_nan=False),file=f)

if __name__=='__main__':
    extract(Path(sys.argv[1]))
