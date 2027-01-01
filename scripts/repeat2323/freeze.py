"""Optional extraction from #2322 f248003e with eight archives present."""
import csv, gzip, json, sys, hashlib
from pathlib import Path
from collections import defaultdict

def extract(source):
    sys.path.insert(0,str(source.resolve()))
    import study
    for line in (source/'inputs.sha256').read_text().splitlines()[:10]:
        digest, name = line.split()
        assert hashlib.sha256((source/name).read_bytes()).hexdigest()==digest
    with (source/'btc.csv').open() as f:
        btc={d:float(v) for d,v in csv.reader(f)}
    windows=defaultdict(list)
    for i in range(8):
        with gzip.open(source/f'quarter{i}.gz','rt') as f:
            for r in map(json.loads,f):
                if r['status']!='signal':
                    continue
                try:
                    row=study.observe(r,btc)
                except ValueError as exc:
                    if str(exc) not in ('bounds','gap'): raise
                    continue
                path=row.pop('path')
                row.update({f'p{k}':round(v,10) for k,v in enumerate(path)})
                windows[row['month']].append(row)
    for m,rows in windows.items():
        with open(f'data/{m}.csv','w') as f:
            writer=csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n')
            writer.writeheader()
            writer.writerows(sorted(rows,key=lambda x:x['rank']))

if __name__=='__main__':
    extract(Path(sys.argv[1]))
