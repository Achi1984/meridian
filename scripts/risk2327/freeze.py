"""Optional extraction from verified #2307 archive."""
import csv, hashlib, sys
from pathlib import Path
from datetime import date,timedelta
from replay import load

def dates(d):
    return [str(date.fromisoformat(d)-timedelta(days=i)) for i in range(31,0,-1)]

def freeze(src):
    wanted={(c,t) for d,legs in load() for c in ['BTCUSDT']+[l[0] for l in legs] for t in dates(d)}
    found={}
    for line in Path('daily.sha256').read_text().splitlines():
        sha,name=line.split()
        assert hashlib.sha256((src/name).read_bytes()).hexdigest()==sha
        with (src/name).open() as f:
            for c,t,x,_,vol in csv.reader(f):
                if (c,t) in wanted and float(vol)>0 and float(x)>0:
                    assert (c,t) not in found
                    found[c,t]=x
    for i in range(6):
        with open(f'opens{i}.csv','w') as f:
            w=csv.writer(f,lineterminator='\n')
            for c,t in sorted(found)[i::6]:
                w.writerow([c,t,found[c,t]])
    print(len(wanted),len(found))

if __name__=='__main__':
    freeze(Path(sys.argv[1]))
